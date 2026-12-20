from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from src.config import SettingsError, get_settings
from src.i18n import t


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_environment_precedence(tmp_path, monkeypatch):
    # Let monkeypatch restore every variable populated by dotenv.
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "local")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "process-model")
    monkeypatch.setenv("LOCAL_LLM_TIMEOUT", "")
    monkeypatch.delenv("LOCAL_LLM_TIMEOUT")
    (tmp_path / ".env").write_text(
        "CLASSIFIER_PROVIDER=openai\nLOCAL_LLM_MODEL=file-model\nLOCAL_LLM_TIMEOUT=42\n"
    )
    settings = get_settings(tmp_path)
    assert settings.classifier_provider == "local"
    assert settings.classifier_model == "process-model"
    assert settings.local_llm_timeout == 42


@pytest.mark.parametrize("name", ["LOCAL_LLM_TIMEOUT", "LOCAL_LLM_VALIDATION_RETRIES"])
def test_safe_numeric_errors(tmp_path, monkeypatch, name):
    monkeypatch.setenv(name, "invalid-test-value")
    with pytest.raises(SettingsError) as error:
        get_settings(tmp_path)
    assert name in str(error.value)
    assert "invalid-test-value" not in str(error.value)


def test_database_location(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_PATH")
    assert get_settings(tmp_path).database_path == tmp_path / "data" / "papers.db"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATABASE_PATH", "demo.db")
    assert get_settings(tmp_path / "project").database_path == tmp_path / "demo.db"
    monkeypatch.setenv("DATABASE_PATH", "papers/inbox/demo.db")
    with pytest.raises(SettingsError):
        get_settings(tmp_path)
    assert not (tmp_path / "papers").exists()


def test_inactive_openai_model_does_not_block_local_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "local")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "local-model")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-long-api-key")
    monkeypatch.setenv("OPENAI_MODEL", "synthetic-long-api-key")
    settings = get_settings(tmp_path)
    assert settings.classifier_model == "local-model"
    assert "synthetic-long-api-key" not in repr(settings)
    assert str(tmp_path) not in repr(settings)


def test_short_placeholder_does_not_block_normal_model(tmp_path, monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "gpt")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")
    assert get_settings(tmp_path).classifier_model == "gpt-4o-mini"


@pytest.mark.parametrize("provider,model_variable", [
    ("local", "LOCAL_LLM_MODEL"),
    ("openai", "OPENAI_MODEL"),
])
def test_key_in_active_model_is_rejected_without_disclosure(
    tmp_path, monkeypatch, provider, model_variable,
):
    key = "synthetic-long-api-key"
    monkeypatch.setenv("CLASSIFIER_PROVIDER", provider)
    monkeypatch.setenv("OPENAI_API_KEY", key)
    monkeypatch.setenv(model_variable, "model-" + key)
    with pytest.raises(SettingsError) as error:
        get_settings(tmp_path)
    assert key not in str(error.value)


def test_short_key_exactly_equal_to_active_model_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "local")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "dummy")
    with pytest.raises(SettingsError):
        get_settings(tmp_path)


@pytest.mark.parametrize("model", [
    "https://dummy-user:dummy-password@example.invalid/model",
    "model?token=dummy-password",
])
def test_credentials_accidentally_used_as_model_are_not_displayed(tmp_path, monkeypatch, model):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", model)
    with pytest.raises(SettingsError) as error:
        get_settings(tmp_path)
    assert "dummy-password" not in str(error.value)


def test_invalid_model_stops_ui_without_showing_credentials(monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "https://dummy-user:dummy-password@example.invalid/model")
    app = AppTest.from_file(str(APP)).run(timeout=20)
    assert not app.exception
    assert app.error
    assert "dummy-password" not in str(app.error)


@pytest.mark.parametrize("language", ["ja", "en", "ko"])
def test_external_consent_and_redaction(tmp_path, monkeypatch, language):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy-test-value")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.invalid/private-test-route")
    monkeypatch.setenv("OPENAI_MODEL", "demo-model")
    factory, scan = Mock(), Mock(return_value=[])
    monkeypatch.setattr("src.classifier.create_classifier", factory)
    monkeypatch.setattr("src.scanner.scan_inbox", scan)
    app = AppTest.from_file(str(APP), default_timeout=20)
    app.session_state["ui_language"] = language
    app.run()
    assert not app.exception
    assert app.button(key="scan_inbox").disabled
    assert [x.value for x in app.sidebar.warning] == [
        t("external_fields", language), t("custom_endpoint", language),
    ]
    assert "demo-model" in app.sidebar.caption[-1].value
    assert "openai" in app.sidebar.caption[-2].value
    assert "dummy-test-value" not in str(app.sidebar)
    assert "private-test-route" not in str(app.sidebar)
    factory.assert_not_called()
    app.checkbox(key="confirm_external").check().run()
    assert not app.button(key="scan_inbox").disabled
    app.button(key="scan_inbox").click().run()
    assert not app.exception
    factory.assert_called_once()
    scan.assert_called_once()
    app.checkbox(key="confirm_external").uncheck().run()
    assert app.button(key="scan_inbox").disabled


@pytest.mark.parametrize("provider", ["invalid-test-input", "openai"])
def test_no_external_request_without_valid_setup(monkeypatch, provider):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", provider)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = AppTest.from_file(str(APP)).run(timeout=20)
    assert not app.exception
    assert not app.sidebar.warning
    assert "invalid-test-input" not in str(app.sidebar)
    if provider == "openai":
        assert app.sidebar.info[0].value == t("no_api_key", "ja")
    else:
        assert app.button(key="scan_inbox").disabled
        assert app.sidebar.error[0].value == t("invalid_provider", "ja")


def test_project_streamlit_defaults(monkeypatch):
    import streamlit as st

    monkeypatch.chdir(APP.parent)
    assert st.get_option("server.address") == "127.0.0.1"
    assert st.get_option("browser.gatherUsageStats") is False
