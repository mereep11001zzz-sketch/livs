# On an authorized disposable Windows cloud runner, never on the user's PC.
param(
    [Parameter(Mandatory=$true)][string]$Zip,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$Commit,
    [Parameter(Mandatory=$true)][string]$Report
)
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne 'Win32NT') { throw 'Native Windows required' }
if (Test-Path -LiteralPath $Report) { throw 'The report path must be new' }
$work = Join-Path ([IO.Path]::GetTempPath()) ("livs-qa-" + [guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($work) | Out-Null
$allowed = @('BUILD.json','LIVS.exe','LIVS.pck','COPYRIGHT-Godot.txt','LICENSE-Godot.txt','PLAY.txt')
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $Zip).Path)
try {
    $seen = @{}
    foreach ($entry in $archive.Entries) {
        if ($entry.FullName -cnotin $allowed -or $seen.ContainsKey($entry.FullName) -or $entry.Length -gt 536870912) {
            throw "Unexpected ZIP entry: $($entry.FullName)"
        }
        $seen[$entry.FullName] = $true
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, (Join-Path $work $entry.FullName))
    }
    if ($seen.Count -ne $allowed.Count) { throw 'Incomplete distribution archive' }
} finally { $archive.Dispose() }
$manifest = Get-Content -Raw -LiteralPath (Join-Path $work 'BUILD.json') | ConvertFrom-Json
if ($manifest.commit -cne $Commit -or $manifest.target -cne 'Windows x86_64' -or $manifest.build -cnotmatch '^R[0-9]+\.[0-9]+$') {
    throw 'Commit, build or target mismatch'
}
foreach ($name in $allowed | Where-Object { $_ -ne 'BUILD.json' }) {
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $work $name)).Hash.ToLowerInvariant() -cne $manifest.files.$name) {
        throw "Digest mismatch: $name"
    }
}
$runs = @()
foreach ($actor in @('M01','F01')) {
    $slot = 'cloud-' + [guid]::NewGuid().ToString('N')
    foreach ($mode in @("trace-$actor",'restore')) {
        $logPath = Join-Path $work "$actor-$mode.log"
        $proc = Start-Process -FilePath (Join-Path $work 'LIVS.exe') -WorkingDirectory $work -WindowStyle Hidden -PassThru -ArgumentList @(
            '--headless','--fixed-fps','60','--log-file',('"' + $logPath + '"'),'--',"--test=$mode","--slot=$slot")
        if (-not $proc.WaitForExit(120000)) { $proc.Kill(); throw "Timeout: $actor $mode" }
        $log = Get-Content -LiteralPath $logPath -Raw
        if ($proc.ExitCode -ne 0 -or $log -notmatch ('LIVS_QA\s+' + [regex]::Escape($mode) + '\s+PASS') -or $log -notmatch [regex]::Escape("LIVS_START $($manifest.build)")) {
            throw "Native headless check failed: $actor $mode"
        }
        $runs += [ordered]@{actor=$actor;mode=$mode;slot=$slot;status='PASS'}
    }
}
[ordered]@{commit=$Commit;build=$manifest.build;mode='native Windows headless with isolated test slot';
    runs=$runs;normal_launch='NOT_RUN';rendered_walk='NOT_RUN';user_play='NOT_RUN'} |
    ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Report -Encoding utf8
