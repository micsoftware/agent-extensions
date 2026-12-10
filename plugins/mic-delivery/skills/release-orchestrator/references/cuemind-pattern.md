# CueMind release pattern

CueMind is an example of project-specific release policy, not a default for other repositories. Read CueMind's current `README.md`, scripts, tags, and any newer release guide before acting; these facts can change.

The observed local repository uses production tags shaped like `production-v0.3.22` and versioned installation payload staging. `tools/Build-Release.ps1` runs .NET tests, publishes a self-contained Windows x64 build, and creates a portable ZIP. `tools/Publish-InstallPayload.ps1 -Version <major.minor.patch>` tests by default, refuses an existing versioned payload directory, and passes the version to `dotnet publish`. Separate installer and MSIX scripts are documented in the README. Those scripts package files; they do not by themselves create a Git tag or GitHub release.

For a CueMind release, verify which channel is intended (portable ZIP, installer, MSIX, or store), the exact version in all channel artifacts, fresh staging, required desktop/installer checks, privacy and dependency notices, and any signing or store gates. Check the current branch and remote release state before selecting a tag. Do not treat an unsigned preview package as a signed or store-approved release.
