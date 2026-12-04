# -*- coding: utf-8 -*-
param(
    [Parameter(Mandatory=$true)][string]$ImagesRoot,
    [Parameter(Mandatory=$true)][string]$OutputJson
)

$ErrorActionPreference = "Continue"
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]

# WinRT IAsyncOperation -> Task sarmalayici
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-WinRT($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(15000) | Out-Null
    return $netTask.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) {
    "{}" | Set-Content -Path $OutputJson -Encoding UTF8
    exit 0
}

$results = @{}
if (Test-Path $ImagesRoot) {
    $files = Get-ChildItem -Path $ImagesRoot -Recurse -File | Where-Object { $_.Extension -match '^\.(png|jpg|jpeg|bmp)$' }
    foreach ($f in $files) {
        try {
            $sFile = Await-WinRT ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
            $stream = Await-WinRT ($sFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
            $decoder = Await-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $bitmap = Await-WinRT ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            $ocrRes = Await-WinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $stream.Dispose()
            if ($ocrRes -and $ocrRes.Text) {
                $relKey = $f.FullName.Substring($ImagesRoot.Length).TrimStart('\', '/').Replace('\', '/')
                $results[$relKey] = $ocrRes.Text.Trim()
            }
        } catch {
            # Desteklenmeyen/bozuk gorselleri atla
        }
    }
}

$results | ConvertTo-Json -Depth 3 | Set-Content -Path $OutputJson -Encoding UTF8
Write-Host "OCR_COMPLETED:" $results.Count
