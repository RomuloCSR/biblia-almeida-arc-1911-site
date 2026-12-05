# Capturas com Edge headless (arquivos locais, sem servidor). Saída: _docs\capturas\
$raiz = Split-Path -Parent $PSScriptRoot
$site = Join-Path $raiz 'site\biblia-almeida-arc-1911'
$out  = Join-Path $raiz '_docs\capturas'
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -Filter *.png | Remove-Item
$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
$perfil = Join-Path $env:TEMP 'arc1911-edge-perfil'
$moldura = 'file:///' + ((Join-Path $PSScriptRoot 'moldura-celular.html') -replace '\\', '/')

function Capturar($arquivo, $nome, $tamanho) {
  $url = 'file:///' + ($arquivo -replace '\\', '/')
  if ($tamanho -eq '390,844') { $url = $moldura + '?' + [uri]::EscapeDataString($url) }
  $png = Join-Path $out "$nome.png"
  & $edge --headless --disable-gpu --hide-scrollbars --user-data-dir="$perfil" "--window-size=$tamanho" "--screenshot=$png" $url 2>$null | Out-Null
  Start-Sleep -Milliseconds 300
  "{0}  {1}" -f $png, (Test-Path $png)
}

$paginas = [ordered]@{ 'inicio' = 'index.html'; 'livro-genesis' = 'genesis\livro-de-genesis.html'; 'salmos-23' = 'salmos\salmos23.html'; 'sobre' = 'sobre.html' }
$tamanhos = [ordered]@{ 'pc' = '1360,768'; 'celular' = '390,844' }
foreach ($p in $paginas.Keys) {
  foreach ($t in $tamanhos.Keys) { Capturar (Join-Path $site $paginas[$p]) "$p-$t" $tamanhos[$t] }
}

# Paletas: cópia de Salmos 23 sem o JS, com data-cor/data-modo fixos (a cópia fica ao lado,
# com nome _paleta-*, e é apagada no fim; não entra no zip).
$s23 = Join-Path $site 'salmos\salmos23.html'
$html = [IO.File]::ReadAllText($s23, [Text.Encoding]::UTF8)
foreach ($cor in 'padrao','azul','vinho','verde') {
  foreach ($modo in 'claro','escuro') {
    $tmp = Join-Path $site "salmos\_paleta-$cor-$modo.html"
    $v = $html.Replace('data-cor="padrao" data-modo="claro"', "data-cor=""$cor"" data-modo=""$modo""").Replace('<script src="../js/site.js"></script>', '')
    [IO.File]::WriteAllText($tmp, $v, (New-Object Text.UTF8Encoding $false))
    Capturar $tmp "paleta-$cor-$modo-celular" '390,844'
    Remove-Item $tmp
  }
}

