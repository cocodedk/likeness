#!/bin/sh
# setup-signing.sh
# Generates a release keystore and uploads all 4 GitHub Secrets to cocodedk/likeness.
# Run once from the project root: ./scripts/setup-signing.sh
set -eu

restore_tty() { stty echo 2>/dev/null || true; }
trap restore_tty EXIT INT TERM

REPO="cocodedk/likeness"
case "$REPO" in *'['*) echo "ERROR: REPO still holds a placeholder; set it first (android-setup step 3i)."; exit 1 ;; esac
KEYSTORE="${KEYSTORE_FILE:-$HOME/release.keystore}"  # override: KEYSTORE_FILE=/path/to/key.jks ./scripts/setup-signing.sh
ALIAS="${KEYSTORE_ALIAS:-android}"                   # override: KEYSTORE_ALIAS=mykey ./scripts/setup-signing.sh

echo ""
echo "=== Likeness Release Signing Setup ==="
echo ""

# ── Prerequisites ────────────────────────────────────────────────────────────
command -v keytool >/dev/null 2>&1 || { echo "ERROR: keytool not found — install JDK 17+"; exit 1; }
command -v gh     >/dev/null 2>&1 || { echo "ERROR: gh not found — install GitHub CLI";    exit 1; }
command -v base64 >/dev/null 2>&1 || { echo "ERROR: base64 not found";                     exit 1; }

gh auth status >/dev/null 2>&1 || { echo "ERROR: gh not authenticated — run: gh auth login"; exit 1; }

# ── Keystore ─────────────────────────────────────────────────────────────────
if [ -f "$KEYSTORE" ]; then
    echo "Found existing keystore: $KEYSTORE"
    echo "Skipping generation — using existing file."
else
    echo "Generating release keystore..."
    echo "You will be prompted for a keystore password, a key password,"
    echo "and some name/org fields (those can be anything)."
    echo ""
    # RSA 2048 bits; validity 10000 days (~27 years) so the key outlives the app.
    keytool -genkey -v \
        -keystore "$KEYSTORE" \
        -alias "$ALIAS" \
        -keyalg RSA -keysize 2048 -validity 10000
fi

# ── Read passwords securely ───────────────────────────────────────────────────
echo ""
printf "Keystore password: "
stty -echo 2>/dev/null || true
IFS= read -r KSPASS
restore_tty
case "$KSPASS" in
  *'"'*)
    echo 'ERROR: Password must not contain " (double quote).'
    exit 1
    ;;
esac
echo ""

printf "Key password (Enter = same as keystore password): "
stty -echo 2>/dev/null || true
IFS= read -r KEYPASS
restore_tty
case "$KEYPASS" in
  *'"'*)
    echo 'ERROR: Key password must not contain " (double quote).'
    exit 1
    ;;
esac
echo ""

[ -z "$KEYPASS" ] && KEYPASS="$KSPASS"

# ── Verify ───────────────────────────────────────────────────────────────────
echo "Verifying keystore..."
# Signing a scratch jar opens the private key, so a wrong key password fails here (keytool -list never opens it).
PROBE=$(mktemp -d)
printf x > "$PROBE/f" && (cd "$PROBE" && jar cf probe.jar f) &&
    jarsigner -keystore "$KEYSTORE" -storepass "$KSPASS" -keypass "$KEYPASS" "$PROBE/probe.jar" "$ALIAS" \
    >/dev/null 2>&1 && KEY_OK=1 || KEY_OK=0
rm -rf "$PROBE"
[ "$KEY_OK" = 1 ] || {
    echo ""
    echo "ERROR: Wrong password or alias. Nothing was uploaded."
    exit 1
}
echo "✓ Keystore valid"

# ── Upload secrets ────────────────────────────────────────────────────────────
KEYSTORE_B64=$(base64 "$KEYSTORE" | tr -d '\n')

echo "Uploading secrets to $REPO..."
printf '%s' "$KEYSTORE_B64" | gh secret set KEYSTORE_BASE64  --repo "$REPO"
printf '%s' "$KSPASS"       | gh secret set KEYSTORE_PASSWORD --repo "$REPO"
printf '%s' "$ALIAS"        | gh secret set KEY_ALIAS         --repo "$REPO"
printf '%s' "$KEYPASS"      | gh secret set KEY_PASSWORD      --repo "$REPO"

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "✓ All 4 secrets uploaded:"
echo "    KEYSTORE_BASE64    ✓"
echo "    KEYSTORE_PASSWORD  ✓"
echo "    KEY_ALIAS          ✓  ($ALIAS)"
echo "    KEY_PASSWORD       ✓"
echo ""
echo "IMPORTANT: $KEYSTORE is gitignored — back it up somewhere secure."
echo "           If you lose it, you cannot update the app on any store."
echo ""
echo "To release: bump VERSION_NAME and VERSION_CODE in gradle.properties in a PR"
echo "(the first release can skip the bump), merge it, then run:"
echo "  gh workflow run release-apk.yml --repo $REPO"
echo "Likeness.apk then appears at:"
echo "  https://github.com/$REPO/releases/latest/download/Likeness.apk"
