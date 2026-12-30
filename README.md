# 🐱 MeowLint

![License](https://img.shields.io/badge/license-MIT-green)

A deliberately unnecessary Markdown linter that makes every prose clause and sentence more feline 喵～.
在逗号前添加 `喵` 喵，在句尾添加 `喵～` 喵，不额外插入任何标点喵～。

[▶ 观看 40 秒宣传片喵～](MeowLint-%E7%8C%AB%E7%8C%AB%E5%AE%A1%E6%A0%B8%E5%91%98%E9%87%8D%E7%BB%98%E7%89%88.mp4)

## Installation

Requires Python 3.10 or later 喵～.

```sh
git clone https://github.com/yesuright/meowlint.git
cd meowlint
python -m pip install .
```

## Usage

Check the default README without changing it 喵～.

```sh
meowlint
```

Automatically fix a file 喵, or check several files at once 喵～.

```sh
meowlint --fix README.md
meowlint README.md docs/guide.md
python -m meowlint --fix README.md
```

Exit status 0 means purrfect (or fixed successfully) 喵, 1 means a suffix is missing 喵, and 2 means a file could not be processed 喵～.

## Example

Before 喵～:

```markdown
This is a very serious project, and it does important things!
这是一个非常严肃的项目，它很有用！
```

After 喵～:

```markdown
This is a very serious project 喵, and it does important things 喵～!
这是一个非常严肃的项目喵，它很有用喵～！
```

## GitHub Actions

Place the following workflow in your repository to make missing meows fail CI 喵～.

```yaml
name: Require meows
on: [push, pull_request]
permissions:
  contents: read
jobs:
  meowlint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install git+https://github.com/yesuright/meowlint.git
      - run: meowlint README.md
```

For reproducible CI 喵, pin the install URL to a reviewed commit SHA 喵～.

## What counts as a sentence?

MeowLint recognizes common Chinese and English terminal punctuation and treats the last unpunctuated prose fragment as a sentence 喵～.
It adds a short `喵` before existing Chinese or English commas and `喵～` before existing sentence punctuation or at the end of unpunctuated prose 喵～. Numeric separators such as 1,000 are preserved 喵～. Existing short and long suffixes are normalized 喵, and line endings and UTF-8 BOMs are preserved 喵～. A detached suffix such as `上传，喵～` is repaired to `上传喵～` 喵～.
The Markdown scanner skips headings 喵, fenced and indented code 喵, tables 喵, YAML front matter 喵, reference definitions 喵, and common HTML blocks 喵～.
Inline code 喵, link labels and destinations 喵, images 喵, escaped characters 喵, bare URLs and email addresses stay unchanged 喵～.
The scanner is deliberately conservative rather than a complete CommonMark or natural-language parser; unusual nesting and abbreviations may need manual review 喵～.

## Development

```sh
python -m unittest discover -s tests -v
python -m meowlint README.md
```

MIT licensed 喵～.
