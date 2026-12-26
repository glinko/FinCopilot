FROM docker.io/library/node:24.24.0-alpine3.24@sha256:0a86784c21bbebb1d901d01fcfb06659da580c0d7e81a712d93e4fa2fb3a89f0 AS base
# Exact Alpine security replacements; package signatures remain mandatory.
# Artifact identities and dependency closure: docs/security/P0-14_WEB_BASE_REMEDIATION.md.
RUN set -eu; \
    alpine_arch="$(apk --print-arch)"; \
    case "$alpine_arch" in \
        x86_64) \
            busybox_version=1.37.0-r35; \
            zlib_sha=7b05bc778b8b25cd880835b40114182bd4d1581717504d0129c810c0a14291cb; \
            busybox_sha=a3b1ce37f7196f6996a01815b530cbabbef2240880d453302b5a6e5bc9f24dc2; \
            binsh_sha=be137b9cc3e728ce2535d1f32eaeb7700865e7595562c61a2962913e21bf7b6e; \
            ssl_client_sha=80d68aab6e9dbab419e3c0b1db4ad09ba3bd383fcb70661508fc2f1a2625bbcf; \
            libcrypto_sha=4d83ddbbfb98473a7a203abcef0388a1ded210d9e08d9605cc3efb1f5904c817; \
            libssl_sha=f854b75592662f5cf4057386deda2af70b88cf24c688ab516c45bb08039534a4 ;; \
        aarch64) \
            busybox_version=1.37.0-r32; \
            zlib_sha=d3e30d012a3445222b0b4a28f1d4d97ce67387f8b48561921111696da174f0de; \
            busybox_sha=eaeb4010d202044699cf0d58dcf4359bc05091d30cc32f1697daa984a7ec1d00; \
            binsh_sha=532756e34e7416f67a49a95823a37930657edb122b59c43f4c30488558ad52c5; \
            ssl_client_sha=35ae2327d35ec12592ee3e46718dbcb42cac665ec16a1b0b430c331cd4628a97; \
            libcrypto_sha=98038bb712e8e3e9c89e892760c509c4ae2f48a8052d5a5d10973b69c0379ee2; \
            libssl_sha=48f49e5943321632c10d331fe6b27e4e5340df1573f5ee3a42fbe37b63311dc4 ;; \
        s390x) \
            zlib_sha=c99978dc41dd514d42fd4f46f948099073db8bc9b9148e306267c87e6b184882; \
            busybox_sha=7fcafc03889f8bc3a4da20336ef148c70147b90820bf703c9db5f88b8331a8cb; \
            binsh_sha=a739324c3eeddaba4ed8a50dc946979b6a27308267aee72389d4b481ceba4da7; \
            ssl_client_sha=bf4b6cd5a4e56997c40a26e77fa93579608813290c9b0ee6bad0ac0253530b16; \
            libcrypto_sha=9d4a0e91ca991f48a92b216609193f3615f0f911f9fdb7242872d456d108b752; \
            libssl_sha=0ae1ea2776b8d208ce827a9babaac3003a00d3b1c0359d0f3daa769417952d86 ;; \
        *) echo "Unsupported Alpine architecture" >&2; exit 1 ;; \
    esac; \
    apk_dir="$(mktemp -d)"; \
    for package in zlib-1.4-r0 busybox-${busybox_version} busybox-binsh-${busybox_version} ssl_client-${busybox_version} libcrypto3-3.5.10-r0 libssl3-3.5.10-r0; do \
        fetched=false; \
        for mirror in dl-cdn dl-2 dl-3; do \
            if wget -T 30 -q -O "$apk_dir/$package.apk" "https://$mirror.alpinelinux.org/alpine/v3.24/main/$alpine_arch/$package.apk"; then \
                fetched=true; break; \
            fi; \
            echo "Download failed: $package ($alpine_arch) on $mirror.alpinelinux.org" >&2; \
        done; \
        test "$fetched" = true; \
    done; \
    printf '%s  %s\n' \
        "$zlib_sha" "$apk_dir/zlib-1.4-r0.apk" \
        "$busybox_sha" "$apk_dir/busybox-${busybox_version}.apk" \
        "$binsh_sha" "$apk_dir/busybox-binsh-${busybox_version}.apk" \
        "$ssl_client_sha" "$apk_dir/ssl_client-${busybox_version}.apk" \
        "$libcrypto_sha" "$apk_dir/libcrypto3-3.5.10-r0.apk" \
        "$libssl_sha" "$apk_dir/libssl3-3.5.10-r0.apk" | sha256sum -c -; \
    apk add --no-cache --no-network --upgrade \
        "$apk_dir/zlib-1.4-r0.apk" \
        "$apk_dir/busybox-${busybox_version}.apk" \
        "$apk_dir/busybox-binsh-${busybox_version}.apk" \
        "$apk_dir/ssl_client-${busybox_version}.apk" \
        "$apk_dir/libcrypto3-3.5.10-r0.apk" \
        "$apk_dir/libssl3-3.5.10-r0.apk"; \
    rm -rf "$apk_dir"

FROM base AS builder
ENV NEXT_TELEMETRY_DISABLED=1 NODE_OPTIONS=--max-old-space-size=1024
WORKDIR /app
RUN npm install --global pnpm@10.34.9 --ignore-scripts
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
COPY apps/web/package.json ./apps/web/package.json
COPY packages/ui/package.json ./packages/ui/package.json
COPY packages/api-client/package.json ./packages/api-client/package.json
RUN pnpm install --frozen-lockfile --ignore-scripts
COPY apps/web ./apps/web
COPY packages/ui ./packages/ui
COPY packages/api-client ./packages/api-client
RUN pnpm --filter @fincopilot/web build

FROM base AS runtime
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
# Standalone Next and the health probe run Node directly; npm/npx are builder tooling.
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx
COPY --from=builder --chown=node:node /app/apps/web/.next/standalone /app
COPY --from=builder --chown=node:node /app/apps/web/.next/static /app/apps/web/.next/static
COPY --from=builder --chown=node:node /app/apps/web/public /app/apps/web/public
WORKDIR /app/apps/web
USER node
EXPOSE 3000
CMD ["node", "server.js"]
