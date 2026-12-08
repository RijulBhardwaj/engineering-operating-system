# Read-only health check. No writes. WARN is never counted as failure.
# -PluginMode also checks .claude-plugin/ manifests. (No -Json yet: use doctor.sh --json.)
param([switch]$PluginMode)
$RepoDir = Split-Path -Parent $PSScriptRoot
$ClaudeDir = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
$pass = 0; $warn = 0; $fail = 0

function Check($label, $status) {
  "{0,-45} {1}" -f $label, $status
  if ($status -eq "PASS") { $script:pass++ }
  elseif ($status -like "WARN*") { $script:warn++ }
  else { $script:fail++ }
}

if (Get-Command git -ErrorAction SilentlyContinue) { Check "git installed" "PASS" } else { Check "git installed" "FAIL" }
if (Get-Command gh -ErrorAction SilentlyContinue) { Check "gh CLI installed" "PASS" } else { Check "gh CLI installed" "WARN not found (optional)" }
try { gh auth status *> $null; if ($LASTEXITCODE -eq 0) { Check "gh authenticated" "PASS" } else { Check "gh authenticated" "WARN not logged in (optional)" } } catch { Check "gh authenticated" "WARN not logged in (optional)" }
if (Test-Path $ClaudeDir) { Check "~/.claude exists" "PASS" } else { Check "~/.claude exists" "WARN not found (created on first Claude Code run)" }
$claudeMd = Join-Path $ClaudeDir "CLAUDE.md"
if ((Test-Path $claudeMd) -and (Select-String -Path $claudeMd -Pattern "engineering-operating-system" -Quiet -ErrorAction SilentlyContinue)) { Check "global CLAUDE.md linked" "PASS" } else { Check "global CLAUDE.md linked" "WARN optional; run install.ps1 to link" }
if (Test-Path (Join-Path $RepoDir ".git")) { Check "repo is a git checkout" "PASS" } else { Check "repo is a git checkout" "WARN not a git checkout (fine for a plugin install)" }

if ($PluginMode) {
  foreach ($f in "plugin.json", "marketplace.json") {
    $p = Join-Path $RepoDir ".claude-plugin/$f"
    if (-not (Test-Path $p)) { Check ".claude-plugin/$f" "FAIL missing"; continue }
    try { Get-Content $p -Raw | ConvertFrom-Json | Out-Null; Check ".claude-plugin/$f" "PASS" } catch { Check ".claude-plugin/$f" "FAIL invalid JSON" }
  }
}

"---"
"PASS=$pass WARN=$warn FAIL=$fail"
if ($fail -gt 0) { exit 1 }
exit 0
