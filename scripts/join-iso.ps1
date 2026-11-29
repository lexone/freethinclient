$ErrorActionPreference = 'Stop'
$folder = [IO.Path]::GetFullPath($PSScriptRoot)
$metadata = Get-Content -LiteralPath (Join-Path $folder 'iso-manifest.json') -Raw | ConvertFrom-Json
if ($metadata.schema -ne 1) { throw 'Manifesto de ISO nao suportado.' }
function Check-Name([string]$name) {
    if ($name -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]+$' -or [IO.Path]::GetFileName($name) -ne $name) {
        throw 'Nome de arquivo invalido no manifesto.'
    }
}
function Get-Sha256([string]$path) {
    $stream = [IO.File]::OpenRead($path)
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
    finally { $algorithm.Dispose(); $stream.Dispose() }
}
Check-Name $metadata.iso.name
$destination = Join-Path $folder $metadata.iso.name
if (Test-Path -LiteralPath $destination) { throw 'A ISO de destino ja existe. Use uma pasta nova.' }
if ($metadata.iso.sha256 -notmatch '^[a-fA-F0-9]{64}$') { throw 'Hash final invalido.' }
foreach ($part in $metadata.parts) {
    Check-Name $part.name
    $path = Join-Path $folder $part.name
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Parte ausente: $($part.name)" }
    if ((Get-Item -LiteralPath $path).Length -ne [long]$part.size) { throw "Tamanho incorreto: $($part.name)" }
    if ((Get-Sha256 $path) -ne $part.sha256) { throw "SHA-256 incorreto: $($part.name)" }
}
$temporary = Join-Path $folder ('.iso-assembling-' + [guid]::NewGuid().ToString('N'))
if (![IO.Path]::GetFullPath($temporary).StartsWith($folder + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Caminho temporario fora da pasta de download.'
}
try {
    $output = [IO.File]::Open($temporary, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        foreach ($part in $metadata.parts) {
            Write-Host "Montando $($part.name)..."
            $inputFile = [IO.File]::OpenRead((Join-Path $folder $part.name))
            try { $inputFile.CopyTo($output) } finally { $inputFile.Dispose() }
        }
    } finally { $output.Dispose() }
    if ((Get-Item -LiteralPath $temporary).Length -ne [long]$metadata.iso.size -or
        (Get-Sha256 $temporary) -ne $metadata.iso.sha256) {
        throw 'A ISO montada nao corresponde ao tamanho/SHA-256 do manifesto.'
    }
    Move-Item -LiteralPath $temporary -Destination $destination
    Write-Host "ISO pronta: $destination"
    Write-Host "SHA-256 confirmado: $($metadata.iso.sha256)"
} finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
}
