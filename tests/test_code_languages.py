from shared_core.code_languages import (
    CODE_LANGUAGE_OPTIONS,
    prompt_with_code_language,
)


def test_language_options_are_available_and_general_chat_is_unchanged():
    assert [label for label, _ in CODE_LANGUAGE_OPTIONS] == [
        "General chat",
        "Python",
        "C#",
        "JavaScript",
        "TypeScript",
        "C++",
        "Java",
        "HTML/CSS",
        "SQL",
        "Three.js",
    ]
    assert prompt_with_code_language("Explain recursion.", "") == "Explain recursion."


def test_selected_language_guides_code_without_replacing_user_request():
    prompt = "Write a small file parser."

    formatted = prompt_with_code_language(prompt, "TypeScript")

    assert "prefer idiomatic TypeScript" in formatted
    assert "Do not force code when it is not useful." in formatted
    assert formatted.endswith(prompt)
