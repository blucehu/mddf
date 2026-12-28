# -*- coding: utf-8 -*-
from mddf.io_utils import split_sentences, is_quote_independent


def test_split_sentences_basic():
    text = "我爱你。你爱我吗？爱！"
    sents = split_sentences(text)
    assert sents == ["我爱你。", "你爱我吗？", "爱！"]


def test_split_sentences_empty():
    assert split_sentences("") == []

def test_split_sentences_newline():
    text = "第一条标题\n第二条标题\n第三条标题"
    sents = split_sentences(text)
    assert sents == ["第一条标题", "第二条标题", "第三条标题"]


def test_split_sentences_newline_with_punct():
    text = "你好。\n世界！\n再见"
    sents = split_sentences(text)
    assert sents == ["你好。", "世界！", "再见"]


def test_split_sentences_no_newline_unchanged():
    text = "我爱你。你爱我吗？"
    sents = split_sentences(text)
    assert sents == ["我爱你。", "你爱我吗？"]

def test_split_sentences_with_independent_quote():
    text = "他说：“今天天气很好。”然后走了。"
    sents = split_sentences(text, keep_quotes=True)
    # 引号内容独立成句（含句号）
    assert any("“今天天气很好。”" in s for s in sents)


def test_is_quote_independent_with_punct():
    assert is_quote_independent("今天天气很好。") is True


def test_is_quote_independent_short():
    assert is_quote_independent("好") is False


def test_is_quote_independent_verb():
    assert is_quote_independent("他来了吗") is True