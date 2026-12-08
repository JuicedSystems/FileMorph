# Code signing

Unsigned, `FileMorph-win-Setup.exe` makes Windows SmartScreen show *"Windows protected your PC ·
Unknown publisher"* to everyone who downloads it. Signing removes "Unknown publisher" at once and,
as the certificate builds reputation, the warning itself.

The release workflow (`.github/workflows/build-windows.yml`) signs automatically when one of these
is configured, and warns on the run page when neither is.

## Option A: Azure Artifact Signing (formerly Trusted Signing), recommended

About US$10 a month, no hardware token, signs in CI. Needs an organisation or individual identity
validation in Azure.

1. In Azure: create an **Artifact Signing account**, complete identity validation, and create a
   **Public Trust certificate profile**.
2. Create an app registration (service principal) and give it the *Artifact Signing Certificate
   Profile Signer* role on the account.
3. In GitHub → Settings → Secrets and variables → Actions:
   - secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_CLIENT_SECRET`
   - variables `AZURE_SIGN_ENDPOINT` (e.g. `https://eus.codesigning.azure.net/`),
     `AZURE_SIGN_ACCOUNT`, `AZURE_SIGN_PROFILE`

Velopack's `vpk pack --azureTrustedSignFile` then signs FileMorph.exe, the bundled binaries and Setup.exe.

## Option B: a certificate file (.pfx)

For an OV/EV certificate you already have as a .pfx (EV certificates on hardware tokens can't be
used this way):

- secret `SIGN_PFX_BASE64`: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("cert.pfx"))`
- secret `SIGN_PFX_PASSWORD`

## Option C: SignPath Foundation (free for open source)

SignPath signs open-source projects for free after an application
(https://signpath.org/). Their flow signs artifacts through their GitHub action rather than inside
`vpk pack`, so it needs a two-stage build (sign `dist\FileMorph`, then pack, then sign Setup.exe).
Worth it if the cost of Option A matters; ask and the workflow can be adapted once accepted.
