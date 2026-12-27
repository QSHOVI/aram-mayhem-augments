@echo off
setlocal
set "ARAM_CMD=%~f0"
if /I "%~1"=="-SelfTest" goto selftest
start "" "%SystemRoot%\System32\conhost.exe" --headless "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NoLogo -STA -WindowStyle Hidden -Command ". ([scriptblock]::Create(([IO.File]::ReadAllText($env:ARAM_CMD,[Text.Encoding]::UTF8) -split '(?m)^# POWERSHELL\r?$',2)[1])) $env:ARAM_CMD"
exit /b
:selftest
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NoLogo -Command ". ([scriptblock]::Create(([IO.File]::ReadAllText($env:ARAM_CMD,[Text.Encoding]::UTF8) -split '(?m)^# POWERSHELL\r?$',2)[1])) $env:ARAM_CMD -SelfTest"
exit /b %errorlevel%
# POWERSHELL
param([string]$Source,[switch]$SelfTest)
$ErrorActionPreference='Stop'
# The site compares this with APP in template.html and offers the new file to older copies.
$appVersion=3
$mayhemQueues=@(2400,2401,2403,2405,2410,2450,3240,3270,3280)

function New-State {
    @{Active=$false; Playing=$false; Champion=0; Lang='ko'; Open=$false; Hidden=$false
      Closed=$false; HidOnce=$false; Hotkey=$false; Keep=$false}
}
# Pure state transition; no window, process, timer or network access.
function Decide($s,$event,$phase='',$mode='',$queue=0,$champ=0,$screens=1,$lang='ko') {
    $actions=New-Object 'System.Collections.Generic.List[string]'
    switch ($event) {
        'Closed' { $s.Open=$false; $s.Hidden=$false; $s.Closed=$true; return }
        'F9' {
            if (!$s.Hotkey) { return }
            if (!$s.Open) { $s.Open=$true; $s.Closed=$false; $s.Hidden=$false; $actions.Add('OPEN') }
            elseif ($s.Hidden) { $s.Hidden=$false; $actions.Add('SHOW') }
            else { $s.Hidden=$true; $actions.Add('HIDE') }
            return $actions.ToArray()
        }
        'Manual' {
            $s.Closed=$false
            if (!$s.Open) { $s.Open=$true; $s.Hidden=$false; $actions.Add('OPEN') }
            else { $s.Hidden=$false; $actions.Add('SHOW') }
            return $actions.ToArray()
        }
        'Poll' {
            $s.Lang=$lang
            if (($mode -ne 'KIWI' -and $queue -notin $mayhemQueues) -or
                $phase -notin @('ChampSelect','GameStart','InProgress','Reconnect')) { $event='End' }
        }
    }
    if ($event -eq 'End') {
        if ($s.Hotkey) { $actions.Add('F9_OFF') }
        if ($s.Active -and $s.Open) { $actions.Add('CLOSE') }
        if ($s.Active) { $s.Open=$false; $s.Hidden=$false }
        $s.Active=$false; $s.Playing=$false; $s.Hotkey=$false; $s.Champion=0
        $s.Closed=$false; $s.HidOnce=$false
        return $actions.ToArray()
    }
    if ($event -ne 'Poll') { return }
    $s.Active=$true
    if ($phase -eq 'ChampSelect') {
        $s.Playing=$false
        if ($s.Hotkey) { $s.Hotkey=$false; $actions.Add('F9_OFF') }
        if ($champ -gt 0 -and $champ -ne $s.Champion) {
            $s.Champion=$champ; $s.Closed=$false; $s.Hidden=$false
            if ($s.Open) { $actions.Add('SWAP') } else { $actions.Add('OPEN') }
            $s.Open=$true
        }
    } else {
        $s.Playing=$true
        if ($screens -eq 1) {
            if (!$s.Hotkey) { $s.Hotkey=$true; $actions.Add('F9_ON') }
            if (!$s.HidOnce) {
                $s.HidOnce=$true
                if ($s.Open -and !$s.Hidden) { if ($s.Keep) { $actions.Add('SHOW') } else { $s.Hidden=$true; $actions.Add('HIDE') } }
            }
        } elseif ($s.Hotkey) { $s.Hotkey=$false; $actions.Add('F9_OFF') }
    }
    $actions.ToArray()
}
if ($SelfTest) {
    function Check($label,$expected,$actual) {
        $got=@($actual) -join ','
        if ($got -ne $expected) { throw "FAIL $label expected=[$expected] actual=[$got]" }
        if (!$got) { $got='NONE' }
        Write-Output "PASS $label = $got"
    }
    try {
        $s=New-State
        Check '1a select A' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        Check '1b user close' '' (Decide $s Closed)
        Check '1c same A' '' (Decide $s Poll ChampSelect KIWI 2400 555)
        Check '1d end' '' (Decide $s End)
        Check '1e next A' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        $s=New-State
        Check '2a select' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        Check '2b game start' 'F9_ON,HIDE' (Decide $s Poll GameStart KIWI 2400 0 1)
        Check '2c F9' 'SHOW' (Decide $s F9)
        Check '2d reconnect' '' (Decide $s Poll Reconnect KIWI 2400 0 1)
        if ($s.Hidden -or !$s.Hotkey) { throw 'FAIL reconnect state' }
        Check '2e 404' 'F9_OFF,CLOSE' (Decide $s End)
        $s=New-State
        Check '3a select' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555 2)
        Check '3b two monitors' '' (Decide $s Poll InProgress KIWI 2400 0 2)
        if ($s.Hidden -or $s.Hotkey) { throw 'FAIL two monitor state' }
        $s=New-State
        Check '4 normal ARAM' '' (Decide $s Poll ChampSelect ARAM 450 555)
        $s=New-State
        Check '5a select A' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        Check '5b swap B' 'SWAP' (Decide $s Poll ChampSelect KIWI 2400 99)
        $s=New-State
        Check '6a select' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        for ($i=1;$i -lt 20;$i++) { if (Decide $s Failure) { throw 'FAIL a slow client closed the guide' } }
        Check '6b back after failures' '' (Decide $s Poll ChampSelect KIWI 2400 555)
        $s=New-State; $s.Keep=$true
        Check '7a select' 'OPEN' (Decide $s Poll ChampSelect KIWI 2400 555)
        Check '7b keep in game' 'F9_ON,SHOW' (Decide $s Poll GameStart KIWI 2400 0 1)
        Check '7c still in game' '' (Decide $s Poll InProgress KIWI 2400 0 1)
        Check '7d F9' 'HIDE' (Decide $s F9)
        Write-Output 'SelfTest: 7/7 PASS'
        exit 0
    } catch { Write-Output $_.Exception.Message; exit 1 }
}

# SelfTest exits before any persistent path, mutex, process or network use.
$homeDir=Join-Path $env:LOCALAPPDATA 'AramWindow'
$installed=Join-Path $homeDir 'aram-window.cmd'
$shortcut=Join-Path ([Environment]::GetFolderPath('Startup')) 'AramWindow.lnk'
$profileDir=Join-Path $homeDir 'edge'
$logFile=Join-Path $homeDir 'log.txt'
$positionFile=Join-Path $homeDir 'window.txt'
$keepFile=Join-Path $homeDir 'keep.txt'
$utf8=New-Object Text.UTF8Encoding($false)
function Log([string]$code) {
    try {
        $lines=@()
        if ([IO.File]::Exists($logFile)) { $lines=[IO.File]::ReadAllLines($logFile,$utf8) }
        $lines=@($lines | Select-Object -Last 199)
        $lines+=([DateTime]::Now.ToString('yyyy-MM-dd HH:mm:ss')+' '+$code)
        [IO.File]::WriteAllLines($logFile,[string[]]$lines,$utf8)
    } catch {}
}
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms,System.Drawing,System -TypeDefinition @"
using System;
using System.Net;
using System.Net.Security;
using System.Text;
using System.Security.Cryptography.X509Certificates;
using System.Runtime.InteropServices;
using System.Windows.Forms;
public static class AramNative {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left,Top,Right,Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out RECT r);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int mode);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h,uint msg,IntPtr w,IntPtr l);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll")] public static extern bool RegisterHotKey(IntPtr h,int id,uint mods,uint key);
    [DllImport("user32.dll")] public static extern bool UnregisterHotKey(IntPtr h,int id);
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint access,bool inherit,int pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern bool QueryFullProcessImageName(IntPtr h,int flags,StringBuilder path,ref int size);
    // Process.Path is empty when the League client runs as administrator; this query still works.
    public static string ProcessPath(int pid) {
        IntPtr h=OpenProcess(0x1000,false,pid);
        if (h==IntPtr.Zero) return null;
        try { StringBuilder path=new StringBuilder(1024); int size=path.Capacity; return QueryFullProcessImageName(h,0,path,ref size) ? path.ToString() : null; }
        finally { CloseHandle(h); }
    }
    public static void LocalCertificate(HttpWebRequest req) {
        req.ServerCertificateValidationCallback = delegate(object sender,X509Certificate cert,X509Chain chain,SslPolicyErrors errors) {
            return req.RequestUri.Scheme == "https" && req.RequestUri.Host == "127.0.0.1";
        };
    }
}
public sealed class AramHotkeys : NativeWindow, IDisposable {
    public event EventHandler Pressed;
    public AramHotkeys() { CreateHandle(new CreateParams()); }
    protected override void WndProc(ref Message m) {
        if (m.Msg==0x0312 && m.WParam.ToInt32()==1 && Pressed!=null) Pressed(this,EventArgs.Empty);
        else base.WndProc(ref m);
    }
    public void Dispose() { DestroyHandle(); }
}
"@

function Get-Lcu([int]$port,[string]$auth,[string]$endpoint) {
    $req=[Net.HttpWebRequest][Net.WebRequest]::Create("https://127.0.0.1:$port$endpoint")
    $req.Method='GET'; $req.Timeout=1000; $req.ReadWriteTimeout=1000
    $req.Proxy=$null; $req.AllowAutoRedirect=$false
    $req.Headers['Authorization']=$auth
    [AramNative]::LocalCertificate($req)
    try { $response=$req.GetResponse() }
    catch [Net.WebException] {
        if ($_.Exception.Response) {
            $status=[int]$_.Exception.Response.StatusCode
            $_.Exception.Response.Dispose()
            if ($status -eq 404 -and $endpoint -eq '/lol-gameflow/v1/session') { return $null }
        }
        throw
    }
    try {
        $body=New-Object IO.StreamReader($response.GetResponseStream(),[Text.Encoding]::UTF8)
        try { ConvertFrom-Json -InputObject ($body.ReadToEnd()) } finally { $body.Dispose() }
    } finally { $response.Dispose() }
}
# Read from the settings file: asking the client (/riotclient/region-locale) every poll makes it stop answering.
function Client-Language($dir) {
    try {
        $yaml=[IO.File]::ReadAllText((Join-Path $dir 'Config\LeagueClientSettings.yaml'),[Text.Encoding]::UTF8)
        if ($yaml -match '(?m)^\s+locale:\s*"?([A-Za-z_]+)') { if ($Matches[1] -eq 'ja_JP') { return 'ja' } else { return 'ko' } }
    } catch {}
    $state.Lang
}
function Read-Lcu {
    # LeagueClientUx may exit during a match; LeagueClient stays.
    $clients=@(Get-Process -Name LeagueClient,LeagueClientUx -ErrorAction SilentlyContinue)
    if (!$clients.Count) { return @{event='End'} }
    $dirs=@($clients | ForEach-Object { $path=[AramNative]::ProcessPath($_.Id); if ($path) { [IO.Path]::GetDirectoryName($path) } } | Select-Object -Unique)
    foreach ($dir in $dirs) {
        try {
            $file=Join-Path $dir 'lockfile'
            $stream=[IO.File]::Open($file,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
            try {
                $reader=New-Object IO.StreamReader($stream,[Text.Encoding]::UTF8)
                try { $parts=$reader.ReadToEnd().Trim().Split(':') } finally { $reader.Dispose() }
            } finally { $stream.Dispose() }
            $port=0
            if ($parts.Count -ne 5 -or
                ![int]::TryParse($parts[2],[ref]$port) -or $port -lt 1 -or $port -gt 65535 -or
                !$parts[3] -or $parts[4] -ne 'https') { continue }
            $auth='Basic '+[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes('riot:'+$parts[3]))
            try {
                $lang=Client-Language $dir
                $session=Get-Lcu $port $auth '/lol-gameflow/v1/session'
                if ($null -eq $session) { return @{event='End';lang=$lang} }
                $phase=[string]$session.phase; $queue=$session.gameData.queue; $champ=0
                if ($phase -eq 'ChampSelect' -and ($queue.gameMode -eq 'KIWI' -or $queue.id -in $mayhemQueues)) {
                    $champ=[int](Get-Lcu $port $auth '/lol-champ-select/v1/current-champion')
                }
                return @{event='Poll';phase=$phase;mode=[string]$queue.gameMode;queue=[int]$queue.id;champ=$champ;lang=$lang}
            } finally { $auth=$null; $parts=$null }
        } catch { continue }
    }
    Log 'LCU unavailable'
    return @{event='Failure'}
}

$state=New-State
$edge=$null; $handle=[IntPtr]::Zero; $lastPosition=''
$registered=$false; $warnedEdge=$false; $warnedF9=$false; $remove=$false; $stopping=$false
function T($ko,$ja) { if ($state.Lang -eq 'ja') {$ja} else {$ko} }
function Guide-Window {
    if (!$edge -or $handle -eq [IntPtr]::Zero -or ![AramNative]::IsWindow($handle)) { return $false }
    [uint32]$owner=0
    [void][AramNative]::GetWindowThreadProcessId($handle,[ref]$owner)
    return $owner -eq $edge.Id
}
function Save-Position {
    if (!(Guide-Window) -or ![AramNative]::IsWindowVisible($handle) -or [AramNative]::IsIconic($handle)) { return }
    $r=New-Object AramNative+RECT
    if ([AramNative]::GetWindowRect($handle,[ref]$r)) {
        $w=$r.Right-$r.Left; $h=$r.Bottom-$r.Top
        if ($w -lt 200 -or $h -lt 200) { return }
        $p="$($r.Left),$($r.Top),$w,$h"
        if ($p -ne $script:lastPosition) {
            try { [IO.File]::WriteAllText($positionFile,$p,$utf8); $script:lastPosition=$p } catch { Log 'Position save failed' }
        }
    }
}
function Window-Position {
    $screens=[Windows.Forms.Screen]::AllScreens
    try {
        if ([IO.File]::Exists($positionFile)) {
            $v=([IO.File]::ReadAllText($positionFile,$utf8)).Split(',')
            if ($v.Count -eq 4) {
                $r=New-Object Drawing.Rectangle([int]$v[0],[int]$v[1],[int]$v[2],[int]$v[3])
                foreach ($screen in $screens) {
                    if ($r.Width -ge 200 -and $r.Height -ge 200 -and ($screen.WorkingArea.Contains($r) -or ([Drawing.Rectangle]::Intersect($screen.WorkingArea,$r).Width -ge 100 -and [Drawing.Rectangle]::Intersect($screen.WorkingArea,$r).Height -ge 100))) { return $r }
                }
            }
        }
    } catch {}
    $screen=if ($screens.Count -eq 1) {$screens[0]} else {@($screens | Where-Object {!$_.Primary})[0]}
    $a=$screen.WorkingArea
    $w=[Math]::Min($a.Width,480); $h=$a.Height
    $x=$a.Right-$w; $y=$a.Top
    if ($screens.Count -gt 1) {
        $w=[Math]::Min($a.Width,900); $h=[Math]::Min($a.Height,900)
        $x=$a.Left+[int](($a.Width-$w)/2); $y=$a.Top+[int](($a.Height-$h)/2)
    }
    New-Object Drawing.Rectangle($x,$y,$w,$h)
}
function Find-Edge {
    foreach ($dir in @([Environment]::GetEnvironmentVariable('ProgramFiles(x86)'),$env:ProgramFiles,$env:LOCALAPPDATA)) {
        if ($dir) {
            $p=Join-Path $dir 'Microsoft\Edge\Application\msedge.exe'
            if ([IO.File]::Exists($p)) { return $p }
        }
    }
}
function Show-Guide {
    if (Guide-Window) {
        [void][AramNative]::ShowWindow($handle,4)
        # While another app is in front, Windows ignores topmost unless not-topmost is set first.
        [void][AramNative]::SetWindowPos($handle,[IntPtr](-2),0,0,0,0,0x0053)
        if ($state.Playing -and [Windows.Forms.Screen]::AllScreens.Count -eq 1) {
            [void][AramNative]::SetWindowPos($handle,[IntPtr](-1),0,0,0,0,0x0053)
            # Kept open in game: leave the lower right corner free for the minimap.
            $r=New-Object AramNative+RECT; $limit=[int]([Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Height*0.65)
            if ($state.Keep -and [AramNative]::GetWindowRect($handle,[ref]$r) -and ($r.Bottom-$r.Top) -gt $limit) {
                [void][AramNative]::SetWindowPos($handle,[IntPtr]::Zero,0,0,$r.Right-$r.Left,$limit,0x0016)
            }
        }
    }
}
function Close-Guide {
    Save-Position
    if ($edge) {
        try {
            if (!$edge.HasExited) {
                if (Guide-Window) { [void][AramNative]::PostMessage($handle,0x0010,[IntPtr]::Zero,[IntPtr]::Zero) }
                if (!$edge.WaitForExit(6000)) { $edge.Kill(); [void]$edge.WaitForExit(1000) }
            }
        } catch { Log 'Guide close failed' }
        $edge.Dispose()
    }
    $script:edge=$null; $script:handle=[IntPtr]::Zero
}
function Open-Guide {
    try {
        $exe=Find-Edge
        if (!$exe) {
            if (!$script:warnedEdge) {
                $script:warnedEdge=$true
                $tray.ShowBalloonTip(4000,'AramWindow',(T 'Microsoft Edge를 찾을 수 없어요.' 'Microsoft Edge が見つかりません。'),[Windows.Forms.ToolTipIcon]::Warning)
            }
            Log 'Edge missing'; return $false
        }
        $r=Window-Position
        $hash=if ($state.Champion -gt 0) {"champ=$($state.Champion)"} else {'champ'}
        $url="https://qshovi.github.io/aram-mayhem-augments/?app=$appVersion&lang=$($state.Lang)#$hash"
        $argsList=@("--app=$url",'--inprivate',('--user-data-dir="'+$profileDir+'"'),'--no-first-run','--no-default-browser-check',
            "--window-size=$($r.Width),$($r.Height)","--window-position=$($r.X),$($r.Y)")
        $foreground=[AramNative]::GetForegroundWindow()
        $style=if($state.Playing){'Minimized'}else{'Normal'}
        $script:edge=Start-Process -FilePath $exe -ArgumentList $argsList -PassThru -WindowStyle $style
        $until=[DateTime]::UtcNow.AddSeconds(6)
        do {
            Start-Sleep -Milliseconds 100
            $edge.Refresh()
            if ($edge.HasExited) { break }
            $script:handle=$edge.MainWindowHandle
        } while ($handle -eq [IntPtr]::Zero -and [DateTime]::UtcNow -lt $until)
        if ($handle -eq [IntPtr]::Zero) { Close-Guide; Log 'Guide window unavailable'; return $false }
        if ($state.Playing) {
            Show-Guide
            if ([AramNative]::GetForegroundWindow() -eq $handle -and $foreground -ne [IntPtr]::Zero) {
                [void][AramNative]::SetForegroundWindow($foreground)
            }
        }
        return $true
    } catch { Close-Guide; Log 'Guide open failed'; return $false }
}
function Apply-Actions($actions) {
    foreach ($action in $actions) {
        switch ($action) {
            'OPEN' { if (!(Open-Guide)) { $state.Open=$false; $state.Hidden=$false; $state.Closed=$true } }
            'SWAP' { Close-Guide; if (!(Open-Guide)) { $state.Open=$false; $state.Hidden=$false; $state.Closed=$true } }
            'CLOSE' { Close-Guide }
            'HIDE' { Save-Position; if (Guide-Window) { [void][AramNative]::ShowWindow($handle,0) } }
            'SHOW' { Show-Guide }
            'F9_ON' {
                $script:registered=[AramNative]::RegisterHotKey($keys.Handle,1,0x4000,0x78)
                if (!$registered -and !$script:warnedF9) {
                    $script:warnedF9=$true
                    $tray.ShowBalloonTip(4000,'AramWindow',(T 'F9를 다른 프로그램이 쓰고 있어요.' 'F9 は別のプログラムが使用中です。'),[Windows.Forms.ToolTipIcon]::Warning)
                    Log 'F9 unavailable'
                }
            }
            'F9_OFF' {
                if ($registered) { [void][AramNative]::UnregisterHotKey($keys.Handle,1); $script:registered=$false }
            }
        }
    }
}
function New-CardIcon {
    $bmp=New-Object Drawing.Bitmap(32,32)
    $g=[Drawing.Graphics]::FromImage($bmp); $g.SmoothingMode='AntiAlias'
    $g.FillPolygon((New-Object Drawing.SolidBrush([Drawing.Color]::FromArgb(240,136,180))),[Drawing.Point[]]@('9,0','23,0','28,5','28,26','23,31','9,31','4,26','4,5'))
    $g.FillPolygon((New-Object Drawing.SolidBrush([Drawing.Color]::FromArgb(22,22,22))),[Drawing.Point[]]@('16,7','23,15','16,23','9,15'))
    $g.Dispose()
    [Drawing.Icon]::FromHandle($bmp.GetHicon())
}
function Show-Message($text) {
    $script:messageOwner=New-Object Windows.Forms.Form -Property @{TopMost=$true}
    try { [void][Windows.Forms.MessageBox]::Show($messageOwner,$text,'AramWindow') } finally { $messageOwner.Dispose() }
}
function Update-Menu {
    $openItem.Text=T '도감 열기' '図鑑を開く'
    $keepItem.Text=T '게임 중에도 계속 띄우기' '試合中も表示したままにする'
    $keepItem.Checked=$state.Keep
    $stopItem.Text=T '끄기' '終了'
    $removeItem.Text=T '제거' '削除'
}
function Check-Window {
    if ($state.Open -and !(Guide-Window)) { Close-Guide; Apply-Actions (Decide $state Closed) }
    else { Save-Position }
}
function Stop-Run {
    $script:stopping=$true
    if ($timer) { $timer.Stop() }
    if ($messageOwner) { $messageOwner.Dispose() } # closes a message box that is still open
    [Windows.Forms.Application]::ExitThread()
}

# Serialize replacement; a new instance asks only this application's old instance to stop.
$setup=New-Object Threading.Mutex($false,'Local\AramWindow.Setup')
$single=New-Object Threading.Mutex($false,'Local\AramWindow.Run')
$stopSignal=New-Object Threading.EventWaitHandle($false,[Threading.EventResetMode]::AutoReset,'Local\AramWindow.Stop')
$setupHeld=$false; $runHeld=$false
try {
    try { $setupHeld=$setup.WaitOne(30000) } catch [Threading.AbandonedMutexException] { $setupHeld=$true }
    if (!$setupHeld) { exit 1 }
    try { $runHeld=$single.WaitOne(0) } catch [Threading.AbandonedMutexException] { $runHeld=$true }
    if (!$runHeld) {
        [void]$stopSignal.Set()
        try { $runHeld=$single.WaitOne(30000) } catch [Threading.AbandonedMutexException] { $runHeld=$true }
    }
    if (!$runHeld) { exit 1 }
    [void]$stopSignal.Reset()
    [void][IO.Directory]::CreateDirectory($homeDir)
    $firstRun=![string]::Equals([IO.Path]::GetFullPath($Source),[IO.Path]::GetFullPath($installed),[StringComparison]::OrdinalIgnoreCase)
    if ($firstRun) { [IO.File]::Copy($Source,$installed,$true) }
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut($shortcut)
    # Windows Terminal ignores -WindowStyle Hidden, so conhost runs PowerShell without a window.
    $link.TargetPath=Join-Path $env:SystemRoot 'System32\conhost.exe'
    $escaped=$installed.Replace("'","''")
    $command='$p='+"'$escaped'"+'; . ([scriptblock]::Create(([IO.File]::ReadAllText($p,[Text.Encoding]::UTF8) -split ''(?m)^# POWERSHELL\r?$'',2)[1])) $p'
    $link.Arguments='--headless "'+(Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe')+'" -NoProfile -NoLogo -STA -WindowStyle Hidden -Command "'+$command+'"'
    $link.WorkingDirectory=$env:LOCALAPPDATA; $link.WindowStyle=7; $link.Save()
    $setup.ReleaseMutex(); $setupHeld=$false

    $keys=New-Object AramHotkeys
    $tray=New-Object Windows.Forms.NotifyIcon
    $tray.Icon=New-CardIcon; $tray.Text='AramWindow'
    $menu=New-Object Windows.Forms.ContextMenuStrip
    $openItem=$menu.Items.Add(''); $keepItem=$menu.Items.Add(''); $stopItem=$menu.Items.Add(''); $removeItem=$menu.Items.Add('')
    $state.Lang=if ([Globalization.CultureInfo]::CurrentUICulture.Name -eq 'ja-JP') {'ja'} else {'ko'}
    $state.Keep=[IO.File]::Exists($keepFile)
    Update-Menu
    $tray.ContextMenuStrip=$menu; $tray.Visible=$true
    $timer=New-Object Windows.Forms.Timer
    $timer.Interval=2000
    $timer.Add_Tick({
        $timer.Stop()
        try {
            if ($stopSignal.WaitOne(0)) { Stop-Run; return }
            Check-Window
            $event=Read-Lcu
            if ($event.lang) { $state.Lang=$event.lang }
            $event.s=$state; $event.screens=[Windows.Forms.Screen]::AllScreens.Count
            Apply-Actions (Decide @event)
            Update-Menu
        } catch { Log 'Poll failed' }
        finally {
            if ($stopSignal.WaitOne(0)) { Stop-Run }
            elseif (!$stopping) { $timer.Start() }
        }
    })
    $keys.add_Pressed({
        $timer.Stop()
        try { Check-Window; Apply-Actions (Decide $state F9) } catch { Log 'F9 failed' } finally { if (!$stopping) {$timer.Start()} }
    })
    $openItem.Add_Click({
        $timer.Stop()
        try { Check-Window; Apply-Actions (Decide $state Manual) } catch { Log 'Manual open failed' } finally { if (!$stopping) {$timer.Start()} }
    })
    $keepItem.Add_Click({
        $state.Keep=!$state.Keep
        try { if ($state.Keep) { [IO.File]::WriteAllText($keepFile,'1') } else { [IO.File]::Delete($keepFile) } } catch { Log 'Keep save failed' }
        Update-Menu
        if ($state.Keep -and $state.Playing) { $openItem.PerformClick() }
    })
    $tray.Add_MouseClick({ if ($_.Button -eq 'Left') { $openItem.PerformClick() } })
    $stopItem.Add_Click({ Stop-Run })
    $removeItem.Add_Click({ $script:remove=$true; Stop-Run })
    $timer.Start()
    if ($firstRun) {
        Show-Message (T @'
켜졌어요!

이제 증바람에서 챔피언을 고르면 도감이 저절로 떠요.
컴퓨터를 켤 때도 같이 켜지니 다시 실행하지 않아도 돼요.

· 모니터가 1대면 게임이 시작될 때 숨고, F9를 누르면 다시 보여요.
· 게임 중에도 계속 보고 싶으면 아이콘을 오른쪽 클릭해 「게임 중에도 계속 띄우기」를 켜세요.
· F9를 눌러도 안 보이면 게임 설정에서 「창 모드」를 「테두리 없음」으로 바꿔 주세요.
· 지금 열기: 시계 옆 분홍 카드 아이콘을 누르세요. 안 보이면 ^ 안에 있어요.
· 끄기·제거: 같은 아이콘을 오른쪽 클릭하세요.
'@ @'
起動しました！

これからはメイヘムでチャンピオンを選ぶと、図鑑が自動で開きます。
PCの起動時に自動で立ち上がるので、もう一度実行する必要はありません。

· モニターが1台なら、試合が始まると隠れ、F9でもう一度表示できます。
· 試合中もずっと表示したいときは、アイコンを右クリックして「試合中も表示したままにする」をオンにします。
· F9を押しても見えないときは、ゲームの設定で「ウィンドウモード」を「外枠無しモード」に変えてください。
· 今すぐ開く: 時計の横にあるピンクのカードのアイコンをクリックします。見えないときは ^ の中にあります。
· 終了・削除: 同じアイコンを右クリックします。
'@)
    }
    if (!$stopping) { [Windows.Forms.Application]::Run() }
} catch {
    Log 'Application failed'
    if ($firstRun) { Show-Message (T '켜지 못했어요. 컴퓨터를 다시 켠 뒤 한 번 더 실행해 주세요.' '起動できませんでした。PCを再起動してから、もう一度実行してください。') }
}
finally {
    if ($timer) { $timer.Stop(); $timer.Dispose() }
    if ($registered -and $keys) { [void][AramNative]::UnregisterHotKey($keys.Handle,1) }
    Close-Guide
    if ($keys) { $keys.Dispose() }
    if ($tray) { $tray.Visible=$false; $tray.Dispose() }
    if ($menu) { $menu.Dispose() }
    if ($remove) {
        try {
            if ([IO.File]::Exists($shortcut)) { [IO.File]::Delete($shortcut) }
            if ([IO.Directory]::Exists($homeDir)) { 
                Set-Location -LiteralPath $env:LOCALAPPDATA; [Environment]::CurrentDirectory=$env:LOCALAPPDATA
                if (([IO.File]::GetAttributes($homeDir) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory link' }
                [IO.Directory]::Delete($homeDir,$true)
            }
        } catch {
            [void][Windows.Forms.MessageBox]::Show((T 'AramWindow 폴더를 지우지 못했어요.' 'AramWindow フォルダーを削除できませんでした。'),'AramWindow')
        }
    }
    if ($runHeld) { $single.ReleaseMutex() }
    if ($setupHeld) { $setup.ReleaseMutex() }
    $single.Dispose(); $setup.Dispose(); $stopSignal.Dispose()
}
