import unittest

from meowlint import transform


class CoreTests(unittest.TestCase):
    def check(self, before, after, count=None):
        fixed, findings = transform(before)
        self.assertEqual(fixed, after)
        if count is not None:
            self.assertEqual(len(findings), count)
        self.assertEqual(transform(fixed), (fixed, ()), "second run must not change a byte")

    def test_english(self):
        self.check("Hello. World!", "Hello 喵～. World 喵～!", 2)

    def test_chinese(self):
        self.check("你好。世界！真的吗？", "你好喵～。世界喵～！真的吗喵～？", 3)

    def test_mixed(self):
        self.check("你好!世界。 Really?", "你好喵～!世界喵～。 Really 喵～?", 3)

    def test_no_punctuation(self):
        self.check("有点可爱", "有点可爱喵～", 1)

    def test_existing_suffix(self):
        self.check("你好喵～。 Hello 喵～!\n未加", "你好喵～。 Hello 喵～!\n未加喵～", 1)

    def test_suffix_after_punctuation(self):
        self.check("你好。喵～ Good.喵～", "你好喵～。 Good 喵～.")

    def test_colon(self):
        self.check("Example:", "Example 喵～:", 1)

    def test_heading(self):
        self.check("# Intro!\n\nBody.", "# Intro!\n\nBody 喵～.", 1)

    def test_setext_heading(self):
        self.check("Header!\n=======\n\nBody.\n", "Header!\n=======\n\nBody 喵～.\n", 1)

    def test_fence(self):
        self.check("```py\nprint('Hi.')\n```\n\nDone.", "```py\nprint('Hi.')\n```\n\nDone 喵～.", 1)

    def test_tilde_fence(self):
        self.check("~~~~\n~~~\nUnchanged.\n~~~~\nAfter.", "~~~~\n~~~\nUnchanged.\n~~~~\nAfter 喵～.", 1)

    def test_indented_code(self):
        self.check("    print('Hi.')\n\nDone.", "    print('Hi.')\n\nDone 喵～.", 1)

    def test_inline_code(self):
        self.check("Run `x.y()`. Done.", "Run `x.y()` 喵～. Done 喵～.", 2)

    def test_long_inline_code(self):
        self.check("Run ``foo.`bar``. Done.", "Run ``foo.`bar`` 喵～. Done 喵～.", 2)

    def test_link(self):
        self.check("Read [the docs](https://a.b/path(foo)).", "Read [the docs](https://a.b/path(foo)) 喵～.", 1)

    def test_reference_link(self):
        self.check("Read [docs][ref].\n\n[ref]: https://a.b", "Read [docs][ref] 喵～.\n\n[ref]: https://a.b", 1)

    def test_badge(self):
        self.check("[![CI](https://a.b/x.svg)](https://a.b)\n", "[![CI](https://a.b/x.svg)](https://a.b)\n", 0)

    def test_bare_url(self):
        self.check("See https://example.org/path/. Next.", "See https://example.org/path/ 喵～. Next 喵～.", 2)

    def test_email(self):
        self.check("Email example@example.org. Thanks.", "Email example@example.org 喵～. Thanks 喵～.", 2)

    def test_numbers_abbreviations(self):
        self.check("Use 3.14. Dr. Cat works.", "Use 3.14 喵～. Dr. Cat works 喵～.", 2)

    def test_lists(self):
        self.check("1. First.\n2. Second\n- [ ] Task.", "1. First 喵～.\n2. Second 喵～\n- [ ] Task 喵～.", 3)

    def test_quotes(self):
        self.check("> Here.\n> Wrapped\n> quote.", "> Here 喵～.\n> Wrapped\n> quote 喵～.", 2)

    def test_wrapped_paragraph(self):
        self.check("This is a\nsentence.", "This is a\nsentence 喵～.", 1)

    def test_emphasis(self):
        self.check("**Hello.** *World*","**Hello 喵～.** *World 喵～*", 2)

    def test_frontmatter(self):
        self.check("---\ntitle: Hi.\n---\n\nText.", "---\ntitle: Hi.\n---\n\nText 喵～.", 1)

    def test_table(self):
        self.check("| A | B |\n| --- | --- |\n| X. | Y. |\n\nDone.", "| A | B |\n| --- | --- |\n| X. | Y. |\n\nDone 喵～.", 1)

    def test_html_comment(self):
        self.check("<!-- Private. -->\n\nPublic.", "<!-- Private. -->\n\nPublic 喵～.", 1)

    def test_crlf_trailing_spaces(self):
        self.check("Hello.  \r\n\r\n你好。", "Hello 喵～.  \r\n\r\n你好喵～。", 2)

    def test_line_column(self):
        _, findings = transform("# Heading\n\nOne.\nTwo.")
        self.assertEqual([(f.line, f.column) for f in findings], [(3, 4), (4, 4)])

    def test_chinese_clauses(self):
        self.check("你好，欢迎使用，这是新项目。", "你好喵，欢迎使用喵，这是新项目喵～。", 3)

    def test_english_clauses(self):
        self.check("Hello, world, how are you?", "Hello 喵, world 喵, how are you 喵～?", 3)

    def test_numeric_separators(self):
        self.check("Price is 1,000, and 3.14 is pi.", "Price is 1,000 喵, and 3.14 is pi 喵～.", 2)
        self.check("总共1，000元，已支付。", "总共1，000元喵，已支付喵～。", 2)

    def test_normalize_short_long(self):
        self.check("你好喵～，欢迎喵~，再见喵。", "你好喵，欢迎喵，再见喵～。", 3)
        self.check("结束喵", "结束喵～", 1)

    def test_dangling_comma(self):
        self.check("继续创建公开仓库并上传，喵～", "继续创建公开仓库并上传喵～")
        self.check("继续创建公开仓库并上传，喵～。", "继续创建公开仓库并上传喵～。")
        self.check("继续创建公开仓库并上传", "继续创建公开仓库并上传喵～", 1)

    def test_markdown_commas(self):
        self.check("运行 `f(a,b)`，阅读 [甲，乙](https://a.b/a,b)。",
                   "运行 `f(a,b)` 喵，阅读 [甲，乙](https://a.b/a,b) 喵～。", 2)
        self.check("保留喵～，`原样，喵～`", "保留喵，`原样，喵～`", 1)

    def test_no_injected_commas(self):
        self.check("不需要额外逗号", "不需要额外逗号喵～", 1)

    def test_empty(self):
        self.check("\n\n", "\n\n", 0)


if __name__ == "__main__":
    unittest.main()
