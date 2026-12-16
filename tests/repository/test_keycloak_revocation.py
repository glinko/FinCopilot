"""Offline artifact checks; Java behavior runs against real issuer jars at image build."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = ROOT / "infrastructure/keycloak-revocation"


def test_issuer_and_compiler_are_immutable_linux_amd64_images():
    dockerfile = (ARTIFACT / "Dockerfile").read_text(encoding="utf-8")
    stages = re.findall(r"^FROM --platform=linux/amd64 (\S+) AS (\S+)$", dockerfile, re.M)
    assert stages == [
        (
            "quay.io/keycloak/keycloak:26.8.2@sha256:"
            "7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3",
            "issuer",
        ),
        (
            "eclipse-temurin:21-jdk-noble@sha256:"
            "abf9481575ec50158e91bca2e040d1b2084a19d1489a8be3ec5867ecb24dc902",
            "compiler",
        ),
    ]
    assert "FROM issuer AS owned-revocation" in dockerfile


def test_build_runs_behavior_checks_against_exact_issuer_jars_before_packaging():
    source = (ARTIFACT / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY --from=issuer /opt/keycloak/lib/lib/main/ /build/lib/" in source
    assert source.count("javac --release 21") == 2
    check = "java -ea -cp '/build/lib/*:classes:test-classes'"
    assert source.index(check) < source.index("jar --create")
    assert "cv.rootnode.fincopilot.OwnedRevocationTest" in source
    assert not re.search(r"\b(mvn|maven|gradle|apt-get|curl|wget)\b", source)
    final = source.split("FROM issuer AS owned-revocation", 1)[1]
    assert "fincopilot-owned-revocation.jar /opt/keycloak/providers/" in final
    assert "test-classes" not in final and "ENTRYPOINT" not in final and "USER " not in final


def test_only_owned_global_listeners_are_registered_without_a_public_endpoint():
    resources = ARTIFACT / "src/main/resources"
    entries = list(resources.rglob("*"))
    files = [path for path in entries if path.is_file()]
    assert len(files) == 3
    provider = resources / "META-INF/services/org.keycloak.broker.provider.IdentityProviderFactory"
    assert provider.read_text(encoding="utf-8").splitlines() == [
        "cv.rootnode.fincopilot.OwnedFacebookFactory",
        "cv.rootnode.fincopilot.OwnedAppleFactory",
    ]
    files.remove(provider)
    verifier = resources / "META-INF/services/org.keycloak.authentication.AuthenticatorFactory"
    assert verifier.read_text(encoding="utf-8").splitlines() == [
        "cv.rootnode.fincopilot.OwnedPhoneFactory",
        "cv.rootnode.fincopilot.OwnedBrokerFactory",
    ]
    files.remove(verifier)
    assert files[0].name == "org.keycloak.events.EventListenerProviderFactory"
    assert files[0].read_text(encoding="utf-8").splitlines() == [
        "cv.rootnode.fincopilot.OwnedRevocationFactory",
        "cv.rootnode.fincopilot.OwnedContactNoticeFactory",
    ]


@pytest.mark.parametrize(
    "case",
    [
        "nativeEvents",
        "contactNotice",
        "matchingAuthenticationAndLatePolicy",
        "realmAndTransactionFences",
        "boundedFailures",
        "administrativeEvents",
        "factoryConfiguration",
        "denialOnlyFaultControls",
        "diagnosticProjection",
    ],
)
def test_java_driver_invokes_each_behavioral_case(case):
    source = (ARTIFACT / "test/cv/rootnode/fincopilot/OwnedRevocationTest.java").read_text(
        encoding="utf-8"
    )
    assert f"private static void {case}()" in source
    main = source.split("public static void main(String[] args)", 1)[1]
    assert f"{case}();" in main


def test_revocation_has_no_external_transport_logging_or_contact_reads():
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (ARTIFACT / "src/main/java").rglob("*.java")
        if path.name
        not in {
            "OwnedContactNoticeFactory.java",
            "OwnedPhoneAuthenticator.java",
            "OwnedPhoneService.java",
        }
    )
    assert not re.search(
        r"\b(java\.net|HttpClient|URLConnection|Logger|System\.out|getEmail|"
        r"getRepresentation|updateCredential|setEmail)\b",
        source,
    )
    assert 'new IllegalStateException("Owned credential revocation unavailable")' in source
    assert "setRollbackOnly()" in source
    assert "enlistPrepare(" in source
    # Only the separate, non-authoritative form reservation may be
    # released after completion. Session removal still precedes commit.
    broker = (ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedBrokerService.java").read_text(
        encoding="utf-8"
    )
    assert broker in source
    assert "enlistAfterCompletion(" not in source.replace(broker, "")
    assert broker.count("enlistAfterCompletion(") == 1
    callback = broker.split("tx.enlistAfterCompletion(", 1)[1].split("});", 1)[0]
    assert " ".join(callback.split()) == (
        "new AbstractKeycloakTransaction() { @Override protected void commitImpl() { release(); } "
        "@Override protected void rollbackImpl() { release(); }"
    )
    assert "revokeBroker(realm.getId(), user.getId())" in broker
    assert "tx.setRollbackOnly()" in broker


def test_notice_must_use_private_capture_after_commit_and_never_modify_credentials():
    source = (
        ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedContactNoticeFactory.java"
    ).read_text(encoding="utf-8")
    assert not re.search(
        r"\b(java\.net|HttpClient|URLConnection|Logger|System\.out|System\.err|"
        r"getRepresentation|updateCredential|setEmail|setRollbackOnly|enlistPrepare)\b",
        source,
    )
    assert "manager.enlistAfterCompletion(pending)" in source
    assert "event.getType() != EventType.UPDATE_EMAIL" in source
    assert "user.isEmailVerified()" in source
    assert "if (!captureOnly(smtp)) return;" in source
    assert source.count(".send(") == 1
    assert "EmailSenderProvider.class).send(smtp, change.previous," in source
    assert "change.updated.equals(user.getEmail())" in source


def test_readme_and_factory_agree_on_narrow_configuration_namespace():
    readme = (ARTIFACT / "README.md").read_text(encoding="utf-8")
    factory = (
        ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedRevocationFactory.java"
    ).read_text(encoding="utf-8")
    for field in ("environment", "instance-id", "realm-id"):
        assert f'config.get("{field}")' in factory
        assert f"__{field.upper().replace('-', '_')}=" in readme
    assert '"26.8.2".equals(Version.VERSION)' in factory
    assert "No local/VM image was pulled or built" in readme
    assert "native matrix remains required" in readme


def test_owned_realm_id_retains_full_nonce_within_pinned_36_character_column():
    factory = (
        ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedRevocationFactory.java"
    ).read_text(encoding="utf-8")
    binding = re.search(r'!\("([^"\n]+)" \+ candidate\)\.equals\(realm\)', factory)
    assert binding is not None
    owned = binding[1] + "1234567890abcdef1234567890abcdef"
    assert len(owned) == 35 and len(owned) <= 36
    assert owned.endswith("1234567890abcdef1234567890abcdef")
    assert "realm.length() > 36" in factory
    driver = (ARTIFACT / "test/cv/rootnode/fincopilot/OwnedRevocationTest.java").read_text(
        encoding="utf-8"
    )
    assert '"fincopilot-owned-" + NONCE' in driver
    assert 'invalid.put("realm-id", invalidRealm)' in driver
    assert 'REALM + "00"' in driver


def test_fault_control_is_an_owned_denial_not_a_new_endpoint_or_event_log():
    factory = (
        ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedRevocationFactory.java"
    ).read_text(encoding="utf-8")
    listener = (
        ARTIFACT / "src/main/java/cv/rootnode/fincopilot/OwnedRevocationListener.java"
    ).read_text(encoding="utf-8")
    assert 'FAULT_ATTRIBUTE = "fincopilot.capture.revocationFault"' in factory
    assert "ServerInfoAwareProviderFactory" in factory
    assert "Math.min(32, value + 1)" in factory
    metadata = factory.split("getOperationalInfo()", 1)[1].split("static final class", 1)[0]
    keys = re.findall(r'"(policy_version|before_remove_faults|after_remove_faults)"', metadata)
    assert keys == ["policy_version", "before_remove_faults", "after_remove_faults"]
    assert "nonce" not in metadata and "realmId" not in metadata
    assert '(nonce + ":before_remove").equals(value)' in listener
    assert '(nonce + ":after_remove").equals(value)' in listener
    online = listener.index("bounded(sessions.getUserSessionsStream(realm, user), user)")
    offline = listener.index("bounded(sessions.getOfflineUserSessionsStream(realm, user), user)")
    online_remove = listener.index("sessions.removeUserSession(realm, item)")
    offline_remove = listener.index("sessions.removeOfflineUserSession(realm, item)")
    late_prepare = listener.index("private final class RevocationTransaction")
    # Collect both bounded, validated sets before queuing either removal. The
    # denial hook precedes removal, not the harmless collection of observations.
    assert max(online, offline) < min(online_remove, offline_remove)
    assert listener.index('"before_remove".equals(phase)') < online_remove
    # Native prepare drains session queues; adding removals in our later prepare
    # would miss that flush. Java driver models this once-only native drain.
    assert max(online_remove, offline_remove) < late_prepare
    assert "sessions.removeUserSession" not in listener[late_prepare:]
    assert "sessions.removeOfflineUserSession" not in listener[late_prepare:]
    assert listener.index("UserSessionProvider sessions = session.sessions()") < listener.index(
        "transaction.enlistPrepare("
    )
    assert listener.index("AuthenticationSessionProvider authentication =") < listener.index(
        "transaction.enlistPrepare("
    )
    assert "authSession.setAuthNote(AuthenticationManager.END_AFTER_REQUIRED_ACTIONS" in listener
    assert listener.index('"after_remove".equals(phase)') > listener.index(
        "removeRootAuthenticationSessionsByAuthenticatedUser"
    )
    assert "Logger" not in listener and "System.out" not in listener
