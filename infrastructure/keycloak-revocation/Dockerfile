# Opt-in owned fixture only. Default/shared Keycloak images remain unchanged.
FROM --platform=linux/amd64 quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3 AS issuer
FROM --platform=linux/amd64 eclipse-temurin:21-jdk-noble@sha256:abf9481575ec50158e91bca2e040d1b2084a19d1489a8be3ec5867ecb24dc902 AS compiler
WORKDIR /build
COPY --from=issuer /opt/keycloak/lib/lib/main/ /build/lib/
COPY infrastructure/keycloak-revocation/src/ /build/src/
COPY infrastructure/keycloak-revocation/test/ /build/test/
COPY infrastructure/keycloak-revocation/phone-theme/ /build/src/main/resources/theme-resources/templates/
# Use only jars from the exact issuer image; no Maven, package manager or network dependency.
RUN mkdir classes test-classes && \
    javac --release 21 -cp '/build/lib/*' -d classes $(find src/main/java -name '*.java' -type f) && \
    javac --release 21 -cp '/build/lib/*:classes' -d test-classes $(find test -name '*.java' -type f) && \
    java -ea -cp '/build/lib/*:classes:test-classes' cv.rootnode.fincopilot.OwnedRevocationTest && \
    java -ea -cp '/build/lib/*:classes:test-classes' cv.rootnode.fincopilot.PhoneChallengesTest && \
    java -ea -cp '/build/lib/*:classes:test-classes' cv.rootnode.fincopilot.OwnedAppleSignerTest && \
    cp -r src/main/resources/. classes/ && \
    jar --create --file /build/fincopilot-owned-revocation.jar -C classes .
FROM issuer AS owned-revocation
COPY --from=compiler --chown=1000:0 /build/fincopilot-owned-revocation.jar /opt/keycloak/providers/fincopilot-owned-revocation.jar
LABEL cv.fincopilot.identity-policy="owned-credential-revocation-v1" \
      cv.fincopilot.issuer-version="26.8.2"
