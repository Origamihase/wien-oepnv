"""GitHub's own proxy on its hosted runners (2026-12-24).

Since December 2026 a growing share of GitHub's runners sends requests to
``api.github.com`` through a proxy on the machine itself. The machine's name
server then answers 127.0.0.2, and the address check refused the GitHub API as
an internal address: the Takt-Fallback failed three times on 2026-12-22/23, and
the issue sync of the Update cycle in 18 of 259 runs from 2026-12-19 to 12-23.

``is_runner_proxy`` accepts exactly this: on a machine GitHub hosts, over HTTPS
with the certificate check, for a host of ``PROXY_TRUSTED_HOSTS``. The conftest
removes ``RUNNER_ENVIRONMENT``, so each test says where it runs.
"""

from __future__ import annotations

import socket
from collections.abc import Callable
from typing import Any
from unittest.mock import Mock

import pytest
import requests
import responses

import src.utils.http as http
from src.feed.reporting import RunReport
from src.feed_watch.issues import IssueClient
from src.health_check import github_runs
from src.ki_waechter.dispatch import WatcherClient
from src.takt_fallback import ActionsClient
from tests._conftest.http_bindings import setattr_all

API = "https://api.github.com"
RUNNER_PROXY = "127.0.0.2"


def _answer(monkeypatch: pytest.MonkeyPatch, *addresses: str) -> None:
    """Let the name server answer *addresses* for every name."""

    def _resolve(_hostname: str) -> list[tuple[Any, ...]]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 0)) for address in addresses]

    setattr_all(monkeypatch, "_resolve_hostname_safe", _resolve)


@pytest.fixture
def redirected_runner(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """A hosted runner with GitHub's proxy; returns the addresses connections are pinned to."""
    monkeypatch.setenv("RUNNER_ENVIRONMENT", "github-hosted")
    monkeypatch.setenv("GITHUB_REPOSITORY", "demo/repo")
    monkeypatch.setenv("GITHUB_TOKEN", "secret-token")
    monkeypatch.setenv("GITHUB_API_URL", API)
    _answer(monkeypatch, RUNNER_PROXY)
    pinned: list[str] = []
    pinned_session = http._get_pinned_session

    def _record(target_ip: str, *args: Any, **kwargs: Any) -> requests.Session:
        pinned.append(target_ip)
        return pinned_session(target_ip, *args, **kwargs)

    monkeypatch.setattr(http, "_get_pinned_session", _record)
    return pinned


def _response(url: str, peer: str, *, open_socket: bool = True) -> Mock:
    """A response from *peer*; without *open_socket* the server closed the connection."""
    response = Mock()
    response.request.url = url
    response.url = url
    connection = response.raw._connection
    connection._pinned_ip = peer
    if open_socket:
        connection.sock.getpeername.return_value = (peer, 443)
    else:
        connection.sock = None
    return response


@pytest.mark.parametrize("host", sorted(http.PROXY_TRUSTED_HOSTS))
def test_the_proxy_answers_for_a_trusted_host(host: str, redirected_runner: list[str]) -> None:
    url = f"https://{host}/daten?stand=1"
    assert http.validate_http_url(url) == url
    for open_socket in (True, False):
        http.verify_response_ip(_response(url, RUNNER_PROXY, open_socket=open_socket))


@pytest.mark.parametrize(
    ("url", "address"),
    [
        pytest.param("https://rebind-attacker.net/x", RUNNER_PROXY, id="other-host"),
        pytest.param("https://api.github.com.rebind-attacker.net/x", RUNNER_PROXY, id="lookalike-host"),
        pytest.param("http://api.github.com/x", RUNNER_PROXY, id="no-tls"),
        pytest.param("https://api.github.com:8443/x", RUNNER_PROXY, id="other-port"),
        pytest.param("https://api.github.com/x", "10.0.0.5", id="private"),
        pytest.param("https://api.github.com/x", "169.254.169.254", id="metadata-service"),
        pytest.param("https://api.github.com/x", "0.0.0.0", id="unspecified"),  # noqa: S104 - answer to refuse
    ],
)
def test_nothing_else_gets_through(
    url: str, address: str, redirected_runner: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _answer(monkeypatch, address)
    assert http.validate_http_url(url, allowed_ports=(80, 443, 8443)) is None
    with pytest.raises(ValueError, match="No safe IP resolved|Unsafe or invalid URL"):
        http.request_safe(http.session_with_retries("test-agent"), url)
    for open_socket in (True, False):
        with pytest.raises(ValueError, match="DNS Rebinding protection"):
            http.verify_response_ip(_response(url, address, open_socket=open_socket))
    assert redirected_runner == []


@pytest.mark.parametrize("environment", [None, "", "self-hosted"])
def test_only_on_a_machine_github_hosts(
    environment: str | None, redirected_runner: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    if environment is None:
        monkeypatch.delenv("RUNNER_ENVIRONMENT")
    else:
        monkeypatch.setenv("RUNNER_ENVIRONMENT", environment)
    assert http.validate_http_url(f"{API}/x") is None
    with pytest.raises(ValueError, match="No safe IP resolved"):
        http.request_safe(http.session_with_retries("test-agent"), f"{API}/x")
    with pytest.raises(ValueError, match="Connected to unsafe IP"):
        http.verify_response_ip(_response(f"{API}/x", RUNNER_PROXY))


def test_an_internal_address_beside_the_proxy_is_refused(
    redirected_runner: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _answer(monkeypatch, RUNNER_PROXY, "10.0.0.5")
    assert http.validate_http_url(f"{API}/x") is None


@responses.activate
def test_no_request_without_the_certificate_check(
    redirected_runner: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Behind the proxy only the certificate proves who answers.
    for name in ("REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):  # would turn the check on again
        monkeypatch.delenv(name, raising=False)
    responses.get(f"{API}/x", json={})
    session = http.session_with_retries("test-agent")
    with pytest.raises(ValueError, match="without a certificate check"):
        http.request_safe(session, f"{API}/x", verify=False)
    session.verify = False
    with pytest.raises(ValueError, match="without a certificate check"):
        http.request_safe(session, f"{API}/x")
    assert not responses.calls


def _error_report() -> None:
    report = RunReport([("wl", True)])
    report.provider_error("wl", "Fehler im Test")
    report.finish(build_successful=False)
    report.log_results()


@responses.activate
@pytest.mark.parametrize(
    "ask",
    [
        pytest.param(lambda: ActionsClient("demo/repo", "secret-token", API)._request("GET", "/issues"), id="takt-fallback"),
        pytest.param(lambda: IssueClient("demo/repo", "secret-token", API)._request("GET", "/issues"), id="feed-waechter"),
        pytest.param(lambda: WatcherClient("demo/repo", "secret-token", API)._request("GET", "/issues"), id="ki-waechter"),
        pytest.param(lambda: github_runs._github_api_json("/issues"), id="health-check"),
        pytest.param(_error_report, id="error-report"),
    ],
)
def test_every_github_client_works_on_a_redirected_runner(
    ask: Callable[[], object], redirected_runner: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEED_GITHUB_CREATE_ISSUES", "1")
    # The mocked answer has no socket; the peer check has its own tests above.
    monkeypatch.setattr(http, "verify_response_ip", lambda _response: None)
    responses.get(f"{API}/repos/demo/repo/issues", json=[])
    responses.post(f"{API}/repos/demo/repo/issues", json={"html_url": f"{API}/1"}, status=201)

    ask()

    assert redirected_runner == [RUNNER_PROXY]
    assert [call.request.headers["Authorization"] for call in responses.calls] == ["Bearer secret-token"]


def test_a_refused_address_is_named_in_the_log(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Off a runner; "unsafe GitHub API URL" alone did not say why.
    _answer(monkeypatch, RUNNER_PROXY)
    with caplog.at_level("WARNING", logger="src.utils.http"):
        assert http.validate_http_url(f"{API}/x") is None
    assert [record.getMessage() for record in caplog.records] == [
        "Security: URL refused, its host resolves to 127.0.0.2"
    ]
