from tools.check_guard import MAX_BLOCKS, decide, find_weakening


def _diff(path: str, body: str, *, deleted: bool = False) -> str:
    header = f"diff --git a/{path} b/{path}\n"
    if deleted:
        header += "deleted file mode 100644\n"
    header += f"--- a/{path}\n+++ {'/dev/null' if deleted else 'b/' + path}\n@@ -1 +1 @@\n"
    return header + body


def test_clean_change_has_no_signals() -> None:
    diff = _diff("backend/src/api/main.py", "-x = 1\n+x = 2\n")
    assert find_weakening(diff) == []


def test_added_python_skip_and_xfail_are_flagged() -> None:
    diff = _diff(
        "backend/tests/test_stories.py",
        "+@pytest.mark.skip(reason='rikki')\n+@pytest.mark.xfail\n+    pytest.skip('ei nyt')\n",
    )
    signals = find_weakening(diff)
    assert len(signals) == 3
    assert all("backend/tests/test_stories.py" in signal for signal in signals)


def test_added_js_skip_and_only_are_flagged() -> None:
    diff = _diff(
        "frontend/src/App.test.tsx",
        "+it.skip('näyttää listan', () => {\n+describe.only('lomake', () => {\n+xit('x', f)\n",
    )
    assert len(find_weakening(diff)) == 3


def test_removed_test_function_is_flagged() -> None:
    diff = _diff(
        "scripts/tests/test_naming.py",
        "-def test_slugify_removes_punctuation() -> None:\n"
        "-    assert slugify('Testaus & CI!') == 'testaus-ci'\n",
    )
    signals = find_weakening(diff)
    assert any("testejä" in signal for signal in signals)
    assert any("tarkistuksia" in signal for signal in signals)


def test_renamed_test_is_not_flagged() -> None:
    diff = _diff(
        "scripts/tests/test_naming.py",
        "-def test_old_name() -> None:\n+def test_new_name() -> None:\n",
    )
    assert find_weakening(diff) == []


def test_removed_js_expectation_is_flagged() -> None:
    diff = _diff("frontend/src/App.test.tsx", "-  expect(screen.getByText('B-01')).toBeVisible()\n")
    assert any("tarkistuksia" in signal for signal in find_weakening(diff))


def test_deleted_test_file_is_flagged() -> None:
    diff = _diff("backend/tests/test_adrs.py", "-import pytest\n", deleted=True)
    assert any("poistettu" in signal for signal in find_weakening(diff))


def test_skip_text_outside_tests_is_not_flagged() -> None:
    diff = _diff(
        "backend/src/api/backlog/service.py", "+    skip = offset  # it.skip ei ole testi\n"
    )
    assert find_weakening(diff) == []


def test_suppression_comments_are_flagged_in_any_file() -> None:
    diff = _diff(
        "backend/src/api/main.py",
        "+x = f()  # type: ignore\n+y = 1  # noqa: E501\n",
    ) + _diff("frontend/src/App.tsx", "+// eslint-disable-next-line\n+// @ts-expect-error\n")
    assert len(find_weakening(diff)) == 4


def test_loosened_pytest_config_is_flagged() -> None:
    diff = _diff(
        "pyproject.toml",
        '-    "error::DeprecationWarning",\n+addopts = "-ra --deselect backend/tests/test_x.py"\n',
    )
    assert len(find_weakening(diff)) == 2


def test_green_checks_without_signals_allow_stop() -> None:
    decision = decide(checks_ok=True, failure="", blocks_so_far=0, new_signals=[])
    assert not decision.block
    assert decision.system_message == ""


def test_failing_checks_block_stop() -> None:
    decision = decide(checks_ok=False, failure="pytest: 1 failed", blocks_so_far=0, new_signals=[])
    assert decision.block
    assert "pytest: 1 failed" in decision.reason
    assert "heikennä" in decision.reason


def test_failing_checks_release_after_limit_and_tell_user() -> None:
    decision = decide(
        checks_ok=False, failure="pytest: 1 failed", blocks_so_far=MAX_BLOCKS, new_signals=[]
    )
    assert not decision.block
    assert "epäonnistuvat" in decision.system_message


def test_new_weakening_signals_block_even_when_green() -> None:
    decision = decide(checks_ok=True, failure="", blocks_so_far=0, new_signals=["x: skip"])
    assert decision.block
    assert "x: skip" in decision.reason
    assert "x: skip" in decision.system_message


def test_suppression_words_in_documentation_are_not_flagged() -> None:
    diff = _diff("CLAUDE.md", "+- Älä lisää `type: ignore`- tai `eslint-disable`-kommentteja.\n")
    assert find_weakening(diff) == []
