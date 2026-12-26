import pytest
import requests
import responses

from pylibrelinkup import (
    APIUrl,
    AuthenticationError,
    PyLibreLinkUp,
    RedirectError,
    TermsOfUseError,
)
from pylibrelinkup.exceptions import EmailVerificationError, PrivacyPolicyError
from tests.conftest import get_response_json, mocked_responses, pylibrelinkup_client


def test_client_uses_correct_api_url_default():
    """Test that the client uses the correct API URL by default."""
    client = PyLibreLinkUp(email="parp", password="parp")
    assert client.api_url == APIUrl.US.value


def test_authenticate_raises_error_on_incorrect_login(
    mocked_responses, pylibrelinkup_client
):
    """Test that the authenticate method raises an error when the login fails."""
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json={"not": "important"},
        status=200,
    )

    with pytest.raises(AuthenticationError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_sets_token_on_correct_login(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method sets the token on a successful login."""
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("login_response.json"),
        status=200,
    )

    pylibrelinkup_client.client.authenticate()

    assert pylibrelinkup_client.client.token == "parp"


def test_authenticate_raises_error_on_invalid_response(
    mocked_responses, pylibrelinkup_client
):
    """Test that the authenticate method raises an error on invalid response."""
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json={"invalid": "response"},
        status=200,
    )

    with pytest.raises(AuthenticationError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_raises_error_on_http_error(
    mocked_responses, pylibrelinkup_client
):
    """Test that the authenticate method raises an error on HTTP error."""
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json={"error": "Unauthorized"},
        status=401,
    )

    with pytest.raises(requests.exceptions.HTTPError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_raises_terms_of_use_error(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method raises a TermsOfUseError, when the user needs to accept terms of use."""

    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("terms_of_use_response.json"),
        status=200,
    )

    with pytest.raises(TermsOfUseError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_raises_privacy_policy_error(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method raises a PrivacyPolicyError, when the user needs to accept the privacy policy."""

    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("privacy_policy_response.json"),
        status=200,
    )

    with pytest.raises(PrivacyPolicyError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_raise_email_verification_error(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method raises an EmailVerificationError, when the user needs to verify their email."""

    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("email_verification_response.json"),
        status=200,
    )

    with pytest.raises(EmailVerificationError):
        pylibrelinkup_client.client.authenticate()


def test_redirection_response_raises_redirect_error(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method raises a RedirectError, when the user is redirected to a different region."""

    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("redirect_response.json"),
        status=200,
    )

    with pytest.raises(RedirectError):
        pylibrelinkup_client.client.authenticate()


def test_realworldevidence_consent_in_login_response(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method raises an error when the user needs to accept the real world evidence consent."""

    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("realworldevidence_consent_response.json"),
        status=200,
    )

    pylibrelinkup_client.client.authenticate()


def test_authenticate_handles_null_emailday(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that the authenticate method handles None emailDay field correctly.

    Some API responses return None for the emailDay field instead of a list.
    The generic list validator in ConfigBaseModel should automatically convert
    None to an empty list, preventing ValidationErrors.
    """
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/llu/auth/login",
        json=get_response_json("login_response_null_emailday.json"),
        status=200,
    )

    # Should not raise ValidationError
    pylibrelinkup_client.client.authenticate()

    # Verify authentication succeeded
    assert pylibrelinkup_client.client.token == "parp"


def _login_url(fixture) -> str:
    return f"{fixture.api_url.value}/llu/auth/login"


def test_authenticate_does_not_accept_terms_by_default(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that a terms of use step is not accepted unless accept_terms=True is passed."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("terms_of_use_step_response.json"),
        status=200,
    )

    # No /auth/continue/ endpoint is registered, so any attempt to call it would fail the test.
    with pytest.raises(TermsOfUseError):
        pylibrelinkup_client.client.authenticate()


def test_authenticate_accepts_terms_of_use_when_requested(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that authenticate(accept_terms=True) accepts the terms of use and logs in again."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("terms_of_use_step_response.json"),
        status=200,
    )
    accept = mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/auth/continue/tou",
        json={"status": 0},
        status=200,
    )
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("login_response.json"),
        status=200,
    )

    pylibrelinkup_client.client.authenticate(accept_terms=True)

    assert accept.call_count == 1
    assert accept.calls[0].request.headers["authorization"] == "Bearer step-token-tou"
    assert pylibrelinkup_client.client.token == "parp"


def test_authenticate_accepts_terms_of_use_and_privacy_policy(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that consecutive terms of use and privacy policy steps are both accepted."""
    login_url = _login_url(pylibrelinkup_client)
    mocked_responses.add(
        responses.POST,
        login_url,
        json=get_response_json("terms_of_use_step_response.json"),
    )
    accept_tou = mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/auth/continue/tou",
        json={"status": 0},
    )
    mocked_responses.add(
        responses.POST,
        login_url,
        json=get_response_json("privacy_policy_step_response.json"),
    )
    accept_pp = mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/auth/continue/pp",
        json={"status": 0},
    )
    mocked_responses.add(
        responses.POST, login_url, json=get_response_json("login_response.json")
    )

    pylibrelinkup_client.client.authenticate(accept_terms=True)

    assert accept_tou.call_count == 1
    assert accept_pp.call_count == 1
    assert accept_pp.calls[0].request.headers["authorization"] == "Bearer step-token-pp"
    assert pylibrelinkup_client.client.token == "parp"


def test_authenticate_raises_terms_of_use_error_without_step_token(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that a terms of use step without an authTicket still raises, even with accept_terms=True."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("terms_of_use_response.json"),
        status=200,
    )

    with pytest.raises(TermsOfUseError):
        pylibrelinkup_client.client.authenticate(accept_terms=True)


def test_authenticate_does_not_accept_email_verification(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that accept_terms=True does not skip email verification."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("email_verification_response.json"),
        status=200,
    )

    with pytest.raises(EmailVerificationError):
        pylibrelinkup_client.client.authenticate(accept_terms=True)


def test_authenticate_stops_after_too_many_steps(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that authenticate gives up if the API keeps asking for the same step."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("terms_of_use_step_response.json"),
    )
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/auth/continue/tou",
        json={"status": 0},
    )

    with pytest.raises(AuthenticationError):
        pylibrelinkup_client.client.authenticate(accept_terms=True)


def test_authenticate_raises_on_failed_step_acceptance(
    mocked_responses, pylibrelinkup_client, get_response_json
):
    """Test that an HTTP error while accepting a step is raised to the caller."""
    mocked_responses.add(
        responses.POST,
        _login_url(pylibrelinkup_client),
        json=get_response_json("terms_of_use_step_response.json"),
    )
    mocked_responses.add(
        responses.POST,
        f"{pylibrelinkup_client.api_url.value}/auth/continue/tou",
        json={"status": 2},
        status=401,
    )

    with pytest.raises(requests.exceptions.HTTPError):
        pylibrelinkup_client.client.authenticate(accept_terms=True)
