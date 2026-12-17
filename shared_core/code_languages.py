from typing import Final


CODE_LANGUAGE_OPTIONS: Final[tuple[tuple[str, str], ...]] = (
    ("General chat", ""),
    ("Python", "Python"),
    ("C#", "C#"),
    ("JavaScript", "JavaScript"),
    ("TypeScript", "TypeScript"),
    ("C++", "C++"),
    ("Java", "Java"),
    ("HTML/CSS", "HTML/CSS"),
    ("SQL", "SQL"),
    ("Three.js", "Three.js"),
)


def prompt_with_code_language(prompt: str, language: str) -> str:
    if not language:
        return prompt
    return (
        f"For this response, when code is appropriate, prefer idiomatic {language}. "
        "Do not force code when it is not useful. Treat this as a preference, "
        "not a requirement to change the user's request.\n\n"
        f"{prompt}"
    )
