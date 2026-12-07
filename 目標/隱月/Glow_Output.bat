@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

echo ==================================================
echo   正在使用分層式多步引擎處理外光暈 (38x38)...
echo   【注意：此版本將會直接覆蓋目前資料夾的原圖】
echo ==================================================

:: 核心 PowerShell 處理邏輯 (將最終儲存路徑指向 $fullpath 達成直接覆蓋)
set "PS_CODE=Add-Type -AssemblyName System.Drawing; function G($f,$c){ if(-not(Test-Path $f)){return}; $fullpath=(Get-Item $f).FullName; $i=[System.Drawing.Image]::FromFile($fullpath); $b=New-Object System.Drawing.Bitmap 38,38; $g=[System.Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'None'; $g.Clear([System.Drawing.Color]::Transparent); $cl=[System.Drawing.ColorTranslator]::FromHtml('#'+$c); $s=[System.Drawing.Bitmap]::new(38,38); $sg=[System.Drawing.Graphics]::FromImage($s); $sg.SmoothingMode = 'None'; $sg.Clear([System.Drawing.Color]::Transparent); $sg.DrawImage($i,3,3,32,32); $h1=New-Object System.Drawing.Bitmap 38,38; $h1g=[System.Drawing.Graphics]::FromImage($h1); $h1g.Clear([System.Drawing.Color]::Transparent); $h2=New-Object System.Drawing.Bitmap 38,38; $h2g=[System.Drawing.Graphics]::FromImage($h2); $h2g.Clear([System.Drawing.Color]::Transparent); for($x=0;$x -lt 38;$x++){ for($y=0;$y -lt 38;$y++){ $hasAlpha=$false; for($dx=-1;$dx -le 1;$dx++){ for($dy=-1;$dy -le 1;$dy++){ $nx=$x+$dx; $ny=$y+$dy; if($nx -ge 0 -and $nx -lt 38 -and $ny -ge 0 -and $ny -lt 38 -and $s.GetPixel($nx,$ny).A -gt 100){$hasAlpha=$true;break} } if($hasAlpha){break} } if($hasAlpha -and $s.GetPixel($x,$y).A -lt 100){ $h1.SetPixel($x,$y,[System.Drawing.Color]::FromArgb(216,$cl.R,$cl.G,$cl.B)) } } }; for($x=0;$x -lt 38;$x++){ for($y=0;$y -lt 38;$y++){ $hasHalo1=$false; for($dx=-2;$dx -le 2;$dx++){ for($dy=-2;$dy -le 2;$dy++){ $nx=$x+$dx; $ny=$y+$dy; if($nx -ge 0 -and $nx -lt 38 -and $ny -ge 0 -and $ny -lt 38 -and $h1.GetPixel($nx,$ny).A -gt 0){$hasHalo1=$true;break} } if($hasHalo1){break} } if($hasHalo1 -and $s.GetPixel($x,$y).A -lt 100){ $opacity=50; if($h1.GetPixel($x,$y).A -gt 0){$opacity=0} $h2.SetPixel($x,$y,[System.Drawing.Color]::FromArgb($opacity,$cl.R,$cl.G,$cl.B)) } } }; $g.DrawImage($h2,0,0); $g.DrawImage($h1,0,0); $g.DrawImage($s,0,0); $g.Dispose(); $i.Dispose(); $b.Save($fullpath,[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose(); Write-Host '[覆蓋成功]' $f }"

:: 呼叫執行
powershell -NoProfile -ExecutionPolicy Bypass -Command "%PS_CODE%; G 'Origin.png' 'fff085'; G 'Ascent.png' 'fff085';"
powershell -NoProfile -ExecutionPolicy Bypass -Command "%PS_CODE%; G 'M1.png' '85bcff'; G 'M2.png' '85bcff'; G 'M3.png' '85bcff'; G 'M4.png' '85bcff';"
powershell -NoProfile -ExecutionPolicy Bypass -Command "%PS_CODE%; G 'V1.png' 'ff8585'; G 'V2.png' 'ff8585'; G 'V3.png' 'ff8585'; G 'V4.png' 'ff8585';"

echo --------------------------------------------------
echo [完成] 所有原始圖片已成功被外光暈 38x38 版本直接覆蓋！
echo ==================================================
pause