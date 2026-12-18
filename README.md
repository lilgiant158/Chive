# 韭菜 Chive／韭菜注音 Chive Bopomofo

**由開源字型「芫荽」及「注音芫荽」改造而來的非官方衍生字型。** 保留芫荽的字形特色，新增五種由一般到特粗的字重，主要供教材、學習單、教案及簡報使用。

原專案曾以「芫荽（改）」和「芫荽注音（改）」發布兩字重版本；自 v0.2.0-preview 起更名為「韭菜」和「韭菜注音」，以尊重原作、區隔非官方衍生版本並避免字型名稱衝突。本專案並非原作者的官方版本，也不代表原作者背書。

![韭菜及韭菜注音的五種字重比較](images/chive-weights.png)

## 下載字型

**[v0.2.0-preview 版本發布頁](https://github.com/lilgiant158/Iansui-Modified/releases/tag/v0.2.0-preview)**（可下載 Source code (zip)，解壓縮後在 `fonts/Chive/` 或 `fonts/ChiveBpmf/` 找到所需的五個 TTF 檔及授權）。

| 字重 | 數值 | 韭菜｜無注音 | 韭菜注音 |
| --- | ---: | --- | --- |
| Regular 一般 | 400 | [TTF](fonts/Chive/ChiveStudy-Regular.ttf) | [TTF](fonts/ChiveBpmf/ChiveStudyBpmf-Regular.ttf) |
| Medium 中等 | 500 | [TTF](fonts/Chive/ChiveStudy-Medium.ttf) | [TTF](fonts/ChiveBpmf/ChiveStudyBpmf-Medium.ttf) |
| SemiBold 半粗體 | 600 | [TTF](fonts/Chive/ChiveStudy-SemiBold.ttf) | [TTF](fonts/ChiveBpmf/ChiveStudyBpmf-SemiBold.ttf) |
| Bold 粗體 | 700 | [TTF](fonts/Chive/ChiveStudy-Bold.ttf) | [TTF](fonts/ChiveBpmf/ChiveStudyBpmf-Bold.ttf) |
| ExtraBold 特粗體 | 800 | [TTF](fonts/Chive/ChiveStudy-ExtraBold.ttf) | [TTF](fonts/ChiveBpmf/ChiveStudyBpmf-ExtraBold.ttf) |

- [韭菜字型及授權](fonts/Chive/)
- [韭菜注音字型及授權](fonts/ChiveBpmf/)
- [舊版芫荽（改）／芫荽注音（改）v0.1.0-preview](https://github.com/lilgiant158/Iansui-Modified/releases/tag/v0.1.0-preview)：舊版檔案依然保留。

## 安裝及使用

1. 下載所需家族的五款 TTF 與隨附授權文件。不需要安裝 FontForge、Homebrew 或 Python 即可使用。
2. macOS：開啟「字體簿」，安裝五個 TTF。舊版名稱與新版可以並存；既有文件不會自動換成韭菜。
3. 在支援多字重的應用程式中選擇韭菜或韭菜注音，再選取 Regular、Medium、SemiBold、Bold 或 ExtraBold。舊版程式可能只支援一般與粗體，或將額外字重列為獨立字型。Canva 若支援自訂字型，可上傳各個 TTF 測試；第三至第五字重以及局部樣式切換尚未完整驗證。

## 字型製作與限制

Regular 保留原字形；其他字重使用 FreeType 從 Regular 自動擴張輪廓，擴張量依序為 0.008、0.014、0.022、0.030 em。注音版僅加粗主要中文字，原有旁註注音輪廓、注音位置及多音字 IVS/GSUB 資料保持不變。每款韭菜包含 15,215 字形，每款韭菜注音包含 21,809 字形。

所有五種字重均通過既有字形及名稱資料驗證，更名時確認原本的字形、字距與 OpenType 排版資料未發生變動。粗體輪廓由程式自動生成，並非逐字人工描修；繁複漢字可能出現筆畫黏合，Canva 及各作業系統安裝與顯示效果仍待實測。因此目前標記為預覽版，歡迎透過 [Issues](https://github.com/lilgiant158/Iansui-Modified/issues) 回報問題（請勿附上含個資的截圖）。

## 原作與開源授權

衍生來源與原作者：

- **[芫荽 Iansui](https://github.com/ButTaiwan/iansui)**：Copyright 2025 The Iansui Project Authors。韭菜之基礎字型。
- **[注音芫荽 Bpmf Iansui](https://github.com/ButTaiwan/bpmfvs)**：Copyright 2022 But Ko。韭菜注音之基礎字型。
- **[注音 IVS 字型規格](https://github.com/ButTaiwan/bpmfvs)**：Copyright 2020 But Ko，Apache License 2.0。
- **[Klee One](https://github.com/fontworks-fonts/Klee)**：Copyright 2020 The Klee Project Authors；芫荽的上游開源字型。

本衍生字型同樣採用 [SIL Open Font License 1.1](OFL.txt)（OFL）。可自由使用、分享、修改及運用於商用設計；散布字型須保留原作者版權與授權文件，衍生字型也須繼續使用 OFL，不得單獨出售字型檔。注音規格的原有 Apache 2.0 授權及 NOTICE 一併保留。詳見各家族內的授權全文及修改紀錄。

## 重現字型生成

原始字型及授權保留於 `upstream/`；初版的生成腳本和 Regular／Bold 檔保留於 `scripts/` 與 `fonts/IansuiModified/`、`fonts/BpmfModified/`。下列流程自既有初版一般及粗體重建 Medium、SemiBold、ExtraBold，再依五種字重重新命名。需要 Python 3、fontTools 與原生 FreeType 2 函式庫；不同 FreeType 版本可能造成輪廓細微差異。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p build/IansuiModified build/BpmfModified
cp fonts/IansuiModified/*.ttf build/IansuiModified/
cp fonts/BpmfModified/*.ttf build/BpmfModified/
for style in Medium SemiBold ExtraBold; do
  python scripts/make_additional_weights.py build/IansuiModified/HerbStudyModified-Regular.ttf "build/IansuiModified/HerbStudyModified-${style}.ttf" --style "$style"
  python scripts/make_additional_weights.py build/BpmfModified/HerbStudyBpmfModified-Regular.ttf "build/BpmfModified/HerbStudyBpmfModified-${style}.ttf" --style "$style" --bpmf
done
python scripts/rename_chive_family.py build build/renamed
```

打包散布重建字型時，請將 `fonts/Chive/` 或 `fonts/ChiveBpmf/` 中相應授權及修改說明文件一併附上。原始一般與粗體重建方式也可參閱 [v0.1.0-preview 原說明](https://github.com/lilgiant158/Iansui-Modified/tree/v0.1.0-preview#readme)。
