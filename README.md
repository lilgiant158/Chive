# 芫荽（改）與芫荽注音（改）

以開源字型芫荽與注音芫荽為基礎的非官方衍生字型，供教材、學習單、教案與簡報使用。目標是在同一字型家族中使用一般／粗體，而非為局部粗體另換一套字型。

**本專案不是原作者的官方版本，也未獲原作者背書。** 粗體由 FreeType 自動調整輪廓，並非專業字型設計師逐字描修。

## 下載與安裝

從 `fonts/` 下載需要的兩個 TTF 檔案及所在資料夾的授權文件：

| 家族名稱 | 標準（400） | 粗體（700） |
| --- | --- | --- |
| 芫荽（改） | [Regular](fonts/IansuiModified/HerbStudyModified-Regular.ttf) | [Bold](fonts/IansuiModified/HerbStudyModified-Bold.ttf) |
| 芫荽注音（改） | [Regular](fonts/BpmfModified/HerbStudyBpmfModified-Regular.ttf) | [Bold](fonts/BpmfModified/HerbStudyBpmfModified-Bold.ttf) |

一般版 Regular 的輪廓、字距及排版資料與原版相同；Bold 使用先前 Herb Study FT 的加粗參數（每 em 0.022）。注音版僅加粗主要文字，保留旁註注音的原始輪廓、位置及多音字 IVS/GSUB 資訊。

- macOS：在「字體簿」打開並安裝同一組的兩個 TTF。
- Canva：如方案支援上傳自訂字型，將同一家族 Regular 與 Bold 一起上傳至品牌工具組，測試局部粗體及 B 按鈕。部分功能依平台與帳戶而異。
- 不需要安裝 FontForge、Python 或 Homebrew 才能**使用**字型。

## 預覽版品質及限制

本次重新生成的一般版每款 15,215 字形，注音版每款 21,809 字形。已通過結構、全字形 FreeType 讀取與字重資料驗證。注音版保留 2,813 個注音相關字形及原始 cmap/IVS、GSUB 及字元 advance。未逐字進行視覺驗證，繁複漢字可能出現筆畫黏合；Canva 和各作業系統的安裝及局部粗體尚未獨立測試。歡迎透過 Issues 回報字元、應用程式與截圖（避免個資）。

## 重新生成

原始檔案放在 `upstream/`，生成程式在 `scripts/`。Python 3，依賴 fonttools 與 freetype-py：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/make_herb_font_v4.py upstream/Iansui-Regular.ttf upstream/OFL.txt work Bold
python scripts/make_iansui_family.py upstream/Iansui-Regular.ttf work/HerbStudyFT-Bold.ttf upstream/OFL.txt build/IansuiModified
python scripts/make_bpmf_iansui_modified.py upstream/BpmfIansui.zip build/BpmfModified
```

不同 FreeType 版本可能使自動加粗輪廓略有不同。生成時不覆蓋原始檔。建置腳本僅供此衍生字型使用，隨本專案以 OFL 1.1 發布。

## 來源與授權

- [芫荽 Iansui](https://github.com/ButTaiwan/iansui)：原始字型版本 1.012，Copyright 2025 The Iansui Project Authors。
- [注音 IVS 字型規格及注音芫荽 Bpmf Iansui](https://github.com/ButTaiwan/bpmfvs)：Copyright 2022 But Ko（Bpmf Iansui）；注音 IVS 字型規格 Copyright 2020 But Ko。
- [Klee One](https://github.com/fontworks-fonts/Klee)：Copyright 2020 The Klee Project Authors。

字型及衍生字型遵循 SIL Open Font License 1.1。原始著作權、OFL、注音規格的 Apache 2.0 授權及 NOTICE 隨字型提供；請保留這些文件。字型本身不可單獨販售，但可印製教材或製作其他文件。完整授權以原文為準。詳見各字型資料夾的授權文件及修改紀錄。
