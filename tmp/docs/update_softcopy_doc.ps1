$ErrorActionPreference = 'Stop'

$doc1 = 'C:/liqingzhao/AI多模态桌宠操作说明书V1.0.docx'
$doc2 = 'C:/Users/陈哲宇/WPSDrive/1621478089/WPS企业云盘/中南大学/我的企业文档/智能体详细介绍与图鉴.docx'
$tmpRoot = 'C:/liqingzhao/tmp/docs'
$tmpOut = Join-Path $tmpRoot 'doc1_out'
$tmpDoc2 = Join-Path $tmpRoot 'doc2'
$outDir = 'C:/liqingzhao/output/doc'
$outDoc = Join-Path $outDir '多模态智能体系统V1.0_软著说明书.docx'

New-Item -ItemType Directory -Force -Path $tmpRoot | Out-Null
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# Extract DOCX files
if (Test-Path $tmpOut) { Remove-Item -Recurse -Force $tmpOut }
if (Test-Path $tmpDoc2) { Remove-Item -Recurse -Force $tmpDoc2 }
New-Item -ItemType Directory -Force -Path $tmpOut | Out-Null
New-Item -ItemType Directory -Force -Path $tmpDoc2 | Out-Null

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($doc1, $tmpOut)
[System.IO.Compression.ZipFile]::ExtractToDirectory($doc2, $tmpDoc2)

function Load-DocXml($path) {
  $raw = Get-Content -LiteralPath $path -Raw -Encoding Byte
  $utf8 = New-Object System.Text.UTF8Encoding($false,$false)
  $text = $utf8.GetString($raw)
  $settings = New-Object System.Xml.XmlReaderSettings
  $settings.CheckCharacters = $false
  $settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
  $sr = New-Object System.IO.StringReader($text)
  $reader = [System.Xml.XmlReader]::Create($sr, $settings)
  $xml = New-Object System.Xml.XmlDocument
  $xml.Load($reader)
  $reader.Close(); $sr.Close()
  return $xml
}

$doc1XmlPath = Join-Path $tmpOut 'word/document.xml'
$doc2XmlPath = Join-Path $tmpDoc2 'word/document.xml'
$doc1RelsPath = Join-Path $tmpOut 'word/_rels/document.xml.rels'
$doc2RelsPath = Join-Path $tmpDoc2 'word/_rels/document.xml.rels'

$doc1Xml = Load-DocXml $doc1XmlPath
$doc2Xml = Load-DocXml $doc2XmlPath

[xml]$doc1Rels = Get-Content -LiteralPath $doc1RelsPath -Raw
[xml]$doc2Rels = Get-Content -LiteralPath $doc2RelsPath -Raw

$wNs = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
$rNs = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

function Get-ParagraphText($p) {
  $texts = $p.SelectNodes('.//*[local-name()="t"]') | ForEach-Object { $_.'#text' }
  return ($texts -join '')
}

function Get-ParagraphByTextLargestFont($xml, $text) {
  $paras = $xml.SelectNodes('//*[local-name()="body"]//*[local-name()="p"]')
  $candidates = @()
  foreach ($p in $paras) {
    $line = Get-ParagraphText $p
    if ($line -like "*$text*") {
      $szNode = $p.SelectSingleNode('.//*[local-name()="rPr"]/*[local-name()="sz"]')
      $sz = 0
      if ($szNode -ne $null) {
        $val = $szNode.GetAttribute('val', $wNs)
        if (-not $val) { $val = $szNode.GetAttribute('w:val') }
        if ($val) { $sz = [int]$val }
      }
      $candidates += [pscustomobject]@{P=$p; Size=$sz}
    }
  }
  if ($candidates.Count -eq 0) { return $null }
  return ($candidates | Sort-Object Size -Descending | Select-Object -First 1).P
}

function Get-ParagraphByTextFirst($xml, $text) {
  $paras = $xml.SelectNodes('//*[local-name()="body"]//*[local-name()="p"]')
  foreach ($p in $paras) {
    $line = Get-ParagraphText $p
    if ($line -like "*$text*") { return $p }
  }
  return $null
}

function New-ParagraphFromTemplate($templateP, $text, $docXml) {
  $p = $templateP.CloneNode($true)
  foreach ($child in @($p.ChildNodes)) {
    if ($child.LocalName -ne 'pPr') {
      $null = $p.RemoveChild($child)
    }
  }
  $r = $docXml.CreateElement('w','r',$wNs)
  $templateRun = $templateP.SelectSingleNode('./*[local-name()="r"]')
  if ($templateRun -ne $null) {
    $rPr = $templateRun.SelectSingleNode('./*[local-name()="rPr"]')
    if ($rPr -ne $null) {
      $r.AppendChild($rPr.CloneNode($true)) | Out-Null
    }
  }
  $t = $docXml.CreateElement('w','t',$wNs)
  if ($text -match '^\s|\s$') { $null = $t.SetAttribute('xml:space','preserve') }
  $t.InnerText = $text
  $r.AppendChild($t) | Out-Null
  $p.AppendChild($r) | Out-Null
  return $p
}

function New-EmptyParagraph($docXml) {
  return $docXml.CreateElement('w','p',$wNs)
}

function New-PageBreakParagraph($docXml) {
  $p = $docXml.CreateElement('w','p',$wNs)
  $r = $docXml.CreateElement('w','r',$wNs)
  $br = $docXml.CreateElement('w','br',$wNs)
  $null = $br.SetAttribute('type', $wNs, 'page')
  $r.AppendChild($br) | Out-Null
  $p.AppendChild($r) | Out-Null
  return $p
}

# Templates from doc1
$titleTemplate = Get-ParagraphByTextLargestFont $doc1Xml '用户操作说明书'
if (-not $titleTemplate) { $titleTemplate = Get-ParagraphByTextLargestFont $doc1Xml '多模态智能体系统' }
$coverInfoTemplate = Get-ParagraphByTextFirst $doc1Xml '软件版本：V1.0'
$heading1Template = Get-ParagraphByTextLargestFont $doc1Xml '1. 软件概述'
$heading2Template = Get-ParagraphByTextLargestFont $doc1Xml '2.1 硬件环境要求'
$bodyTemplate = Get-ParagraphByTextFirst $doc1Xml '本软件全称为'
if (-not $bodyTemplate) { $bodyTemplate = Get-ParagraphByTextFirst $doc1Xml '软件采用' }

if (-not $titleTemplate -or -not $coverInfoTemplate -or -not $heading1Template -or -not $heading2Template -or -not $bodyTemplate) {
  throw '未能找到所需的模板段落，请检查原始文档内容。'
}

# Build image mapping from doc2
$relsMap2 = @{}
foreach ($rel in $doc2Rels.Relationships.Relationship) {
  $relsMap2[$rel.Id] = $rel.Target
}

# Determine next available rId in doc1
$relsNs = $doc1Rels.DocumentElement.NamespaceURI
$relNodes1 = $doc1Rels.SelectNodes('/*[local-name()="Relationships"]/*[local-name()="Relationship"]')
$maxRid = 0
foreach ($rel in $relNodes1) {
  $id = $rel.Id
  if ($id -match '^rId(\d+)$') {
    $num = [int]$Matches[1]
    if ($num -gt $maxRid) { $maxRid = $num }
  }
}
$nextRid = $maxRid + 1

function Get-ImageParaByLabel($label) {
  $paras = $doc2Xml.SelectNodes('//*[local-name()="body"]//*[local-name()="p"]')
  for ($i=0; $i -lt $paras.Count; $i++) {
    $line = Get-ParagraphText $paras[$i]
    if ($line -like "*$label*") {
      for ($j=$i+1; $j -lt $paras.Count; $j++) {
        $blips = $paras[$j].SelectNodes('.//*[local-name()="blip"]')
        if ($blips.Count -gt 0) { return $paras[$j] }
      }
    }
  }
  return $null
}

$imageLabelToDesc = [ordered]@{
  '角色选择初始界面' = '角色选择界面'
  '主聊天页面' = '主聊天界面'
  'UI - 安眠伴读/睡前诗词' = '睡前伴读界面'
  'UI - 诗词/情诗/语录盲盒配置' = '诗歌盲盒配置'
  '沉浸式结果展示 - 盲盒加载动画' = '盲盒结果展示'
  'UI - AI运势占卜签配置' = '运势占卜配置'
  '沉浸式结果展示 - 运势卜签摇签中' = '运势结果展示'
  'UI - 专属贺词定制配置' = '贺词定制配置'
  '沉浸式结果展示 - 贺词挥毫创作中' = '贺词生成结果'
}

$imageMap = @{}
$imageIndex = 1

function Ensure-Image($label) {
  if ($imageMap.ContainsKey($label)) { return }
  $imgPara = Get-ImageParaByLabel $label
  if (-not $imgPara) { throw "未找到图片段落: $label" }
  $blip = $imgPara.SelectSingleNode('.//*[local-name()="blip"]')
  if (-not $blip) { throw "图片缺少blip: $label" }
  $oldRid = $blip.GetAttribute('embed', $rNs)
  if (-not $oldRid) { $oldRid = $blip.GetAttribute('r:embed') }
  if (-not $oldRid) { throw "无法解析图片关系ID: $label" }
  $target = $relsMap2[$oldRid]
  if (-not $target) { throw "无法找到图片Target: $label ($oldRid)" }

  $newRid = "rId$script:nextRid"
  $script:nextRid++
  $ext = [System.IO.Path]::GetExtension($target)
  if (-not $ext) { $ext = '.png' }
  $newFile = ('ss_{0:00}{1}' -f $script:imageIndex, $ext)
  $script:imageIndex++

  # Copy image file
  $srcImg = Join-Path $tmpDoc2 "word/$target"
  $dstImg = Join-Path $tmpOut "word/media/$newFile"
  Copy-Item -LiteralPath $srcImg -Destination $dstImg -Force

  # Add relationship in doc1
  $relElem = $doc1Rels.CreateElement('Relationship', $relsNs)
  $relElem.SetAttribute('Id', $newRid)
  $relElem.SetAttribute('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
  $relElem.SetAttribute('Target', "media/$newFile")
  $doc1Rels.DocumentElement.AppendChild($relElem) | Out-Null

  # Clone image paragraph and update r:embed
  $imported = $doc1Xml.ImportNode($imgPara, $true)
  $blips = $imported.SelectNodes('.//*[local-name()="blip"]')
  foreach ($b in $blips) {
    $null = $b.SetAttribute('embed', $rNs, $newRid)
  }

  $imageMap[$label] = [pscustomobject]@{
    Node = $imported
    Rid = $newRid
    File = $newFile
  }
}

# Helper to add image + caption
$captionIndex = 1
function Add-ImageWithCaption($body, $label, $captionTemplate, $docXml) {
  Ensure-Image $label
  $imgNode = $imageMap[$label].Node.CloneNode($true)
  $body.AppendChild($imgNode) | Out-Null
  $desc = $imageLabelToDesc[$label]
  $capText = "图$script:captionIndex $desc"
  $script:captionIndex++
  $capPara = New-ParagraphFromTemplate $captionTemplate $capText $docXml
  $body.AppendChild($capPara) | Out-Null
}

# Rebuild document body
$body = $doc1Xml.SelectSingleNode('//*[local-name()="body"]')
$sectPr = $body.SelectSingleNode('./*[local-name()="sectPr"]')
$sectPrClone = $sectPr.CloneNode($true)
$body.RemoveAll()

# Cover page
$titleText = '多模态智能体系统 V1.0 版 说明书'
$body.AppendChild((New-ParagraphFromTemplate $titleTemplate $titleText $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null

$coverInfos = @(
  '软件版本：V1.0',
  '著作权人：陈哲宇 章孜耘',
  '编写日期：2026年1月',
  '文档密级：公开'
)
foreach ($line in $coverInfos) {
  $body.AppendChild((New-ParagraphFromTemplate $coverInfoTemplate $line $doc1Xml)) | Out-Null
}

$body.AppendChild((New-PageBreakParagraph $doc1Xml)) | Out-Null

# 正文内容标题
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '第二部分：正文内容' $doc1Xml)) | Out-Null

# Section 1
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '1. 软件概述 / 引言' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '1.1 目的' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '本软件面向桌面端智能陪伴场景，目标是将传统文化与现代人工智能技术融合，提供跨越时空的历史人物陪伴与互动体验。' $doc1Xml)) | Out-Null

$body.AppendChild((New-ParagraphFromTemplate $heading2Template '1.2 功能简介' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '软件以桌面精灵形式运行，支持文字、语音、图片的多模态对话，并可通过实时视频通话进行沉浸式交流。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '提供角色选择与切换、多会话管理、主动气泡、睡前伴读、诗歌盲盒、AI占卜、贺词定制等特色功能，并支持语音识别与语音播报。' $doc1Xml)) | Out-Null

$body.AppendChild((New-ParagraphFromTemplate $heading2Template '1.3 运行环境' $doc1Xml)) | Out-Null
$envLines = @(
  '操作系统：Windows 10（64位，版本1903及以上）或 Windows 11（64位），macOS 12及以上可运行核心功能。',
  '处理器：Intel Core i5-8400 或 AMD Ryzen 5 2600 及以上。',
  '内存：8GB及以上，推荐16GB。',
  '存储：安装包约200MB，首次运行需下载约1.5GB语音识别模型，建议预留至少2GB可用空间。',
  '显卡：支持OpenGL 3.3及以上。',
  '音频设备：支持麦克风输入，建议具备降噪能力。',
  '摄像头：视频通话功能需要摄像头，建议720P及以上。',
  '网络：大模型与语音合成服务需要稳定互联网连接。'
)
foreach ($line in $envLines) {
  $body.AppendChild((New-ParagraphFromTemplate $bodyTemplate $line $doc1Xml)) | Out-Null
}

# Section 2
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '2. 软件主要功能模块介绍' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '本软件主要功能模块包括：角色选择与主界面、主聊天交互、睡前伴读、诗歌盲盒、AI占卜、贺词定制等。以下按模块说明功能与操作流程。' $doc1Xml)) | Out-Null

# 2.1 角色选择与进入主界面
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.1 角色选择与进入主界面' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：用于选择历史人物角色并进入主聊天界面，初始化角色人设与主题。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：打开软件后进入角色选择界面，浏览角色立绘并单击选中角色。确认后进入主聊天界面。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body '角色选择初始界面' $coverInfoTemplate $doc1Xml
Add-ImageWithCaption $body '主聊天页面' $coverInfoTemplate $doc1Xml

# 2.2 主聊天交互
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.2 主聊天交互（文字/语音/图片）' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：用于与选定角色进行文字、语音和图片多模态对话。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：在主聊天界面输入文字或点击麦克风录音，或点击图片按钮上传图片，系统自动识别并生成回复。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body '主聊天页面' $coverInfoTemplate $doc1Xml

# 2.3 睡前伴读
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.3 睡前伴读/睡前诗词' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：提供安眠伴读与诗词朗诵，适用于放松和睡前陪伴。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：在功能区选择睡前伴读或安眠诗词，进入朗读界面并开始播放。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body 'UI - 安眠伴读/睡前诗词' $coverInfoTemplate $doc1Xml

# 2.4 诗歌盲盒
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.4 诗歌盲盒' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：根据场景生成随机诗词或情诗，提供盲盒式体验。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：在盲盒配置界面选择类型并提交，系统生成盲盒结果并展示。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body 'UI - 诗词/情诗/语录盲盒配置' $coverInfoTemplate $doc1Xml
Add-ImageWithCaption $body '沉浸式结果展示 - 盲盒加载动画' $coverInfoTemplate $doc1Xml

# 2.5 AI占卜运势
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.5 AI占卜运势' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：根据用户信息生成运势卜签与解读结果。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：在运势占卜界面填写必要信息并提交，系统生成卜签结果展示。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body 'UI - AI运势占卜签配置' $coverInfoTemplate $doc1Xml
Add-ImageWithCaption $body '沉浸式结果展示 - 运势卜签摇签中' $coverInfoTemplate $doc1Xml

# 2.6 贺词定制
$body.AppendChild((New-ParagraphFromTemplate $heading2Template '2.6 贺词定制' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '功能说明：为婚礼、生日、开业等场景生成专属贺词。' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '操作流程/使用说明：在贺词定制界面选择场景并填写关键要素，系统生成贺词结果展示。' $doc1Xml)) | Out-Null
Add-ImageWithCaption $body 'UI - 专属贺词定制配置' $coverInfoTemplate $doc1Xml
Add-ImageWithCaption $body '沉浸式结果展示 - 贺词挥毫创作中' $coverInfoTemplate $doc1Xml

# Section 3
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '3. 软件使用详细说明（图文并茂）' $doc1Xml)) | Out-Null

$steps = @(
  @{ Text = '第一步：启动软件进入角色选择界面，选择目标角色。'; Label = '角色选择初始界面' },
  @{ Text = '第二步：进入主聊天页面，查看菜单栏与功能区。'; Label = '主聊天页面' },
  @{ Text = '第三步：在主聊天页面进行文字输入、语音录入或图片上传，完成多模态交互。'; Label = '主聊天页面' },
  @{ Text = '第四步：打开睡前伴读功能，进入安眠诗词朗读界面。'; Label = 'UI - 安眠伴读/睡前诗词' },
  @{ Text = '第五步：打开诗歌盲盒配置界面，选择盲盒类型并提交。'; Label = 'UI - 诗词/情诗/语录盲盒配置' },
  @{ Text = '第六步：查看诗歌盲盒生成结果。'; Label = '沉浸式结果展示 - 盲盒加载动画' },
  @{ Text = '第七步：进入AI运势占卜配置界面并填写信息。'; Label = 'UI - AI运势占卜签配置' },
  @{ Text = '第八步：查看运势卜签结果展示。'; Label = '沉浸式结果展示 - 运势卜签摇签中' },
  @{ Text = '第九步：进入专属贺词定制配置界面并填写要素。'; Label = 'UI - 专属贺词定制配置' },
  @{ Text = '第十步：查看贺词生成结果。'; Label = '沉浸式结果展示 - 贺词挥毫创作中' }
)

foreach ($step in $steps) {
  $body.AppendChild((New-ParagraphFromTemplate $bodyTemplate $step.Text $doc1Xml)) | Out-Null
  Add-ImageWithCaption $body $step.Label $coverInfoTemplate $doc1Xml
}

# Section 4
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '4. 技术特点说明' $doc1Xml)) | Out-Null
$techLines = @(
  '采用PySide6构建无边框透明桌面精灵界面，支持拖拽移动和边缘吸附。',
  '多线程异步架构，音频录制、网络请求、界面渲染分离执行，保证流畅体验。',
  '集成本地语音识别模型（FunASR/SenseVoiceSmall）与VAD语音端点检测，提升识别准确率。',
  '支持流式TTS语音合成，边生成边播报，降低延迟。',
  '支持图片理解与视频通话等多模态能力，提升沉浸感。',
  '多会话管理与本地JSON持久化存储，保证数据隔离与隐私。'
)
foreach ($line in $techLines) {
  $body.AppendChild((New-ParagraphFromTemplate $bodyTemplate $line $doc1Xml)) | Out-Null
}

# Summary
$body.AppendChild((New-ParagraphFromTemplate $heading1Template '总结' $doc1Xml)) | Out-Null
$body.AppendChild((New-ParagraphFromTemplate $bodyTemplate '本说明书按照软著审查要求，对软件的背景、功能模块、操作流程和技术特点进行了结构化说明，并配以真实界面截图，便于快速核验软件功能与一致性。' $doc1Xml)) | Out-Null

# Append sectPr at end
$body.AppendChild($sectPrClone) | Out-Null

# Save updated XML
$doc1Xml.Save($doc1XmlPath)
$doc1Rels.Save($doc1RelsPath)

# Repack docx
if (Test-Path $outDoc) { Remove-Item -Force $outDoc }
[System.IO.Compression.ZipFile]::CreateFromDirectory($tmpOut, $outDoc)

Write-Output "DONE: $outDoc"
