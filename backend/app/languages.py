"""The languages LogicLens listens to and speaks.

Saaras, Mayura, Bulbul and Sarvam 105B all list these eleven at
https://docs.sarvam.ai/api/getting-started/supported-languages.md (checked 25 December 2026).
README.md says which of them were tested, and how.
"""

from typing import Literal, NamedTuple

SpeechLanguage = Literal[
    "te-IN", "ta-IN", "hi-IN", "kn-IN", "ml-IN", "mr-IN", "bn-IN", "gu-IN", "pa-IN", "od-IN", "en-IN"
]  # fmt: skip


class Language(NamedTuple):
    voice: str
    script: str  # a pattern that finds a letter of its script


LANGUAGES: dict[SpeechLanguage, Language] = {
    "te-IN": Language("kavitha_te_conversation", r"[\u0c00-\u0c7f]"),
    "ta-IN": Language("gokul_ta_narration", r"[\u0b80-\u0bff]"),
    "hi-IN": Language("ritu_hi_edtech", r"[\u0900-\u097f]"),
    "kn-IN": Language("chaitra_kn_conversation", r"[\u0c80-\u0cff]"),
    "ml-IN": Language("nimisha_ml_companion", r"[\u0d00-\u0d7f]"),
    "mr-IN": Language("mrunal_mr_narration", r"[\u0900-\u097f]"),
    "bn-IN": Language("roopa_bn_conversational", r"[\u0980-\u09ff]"),
    "gu-IN": Language("pooja_gu_conversational", r"[\u0a80-\u0aff]"),
    "pa-IN": Language("harpreet_pa_narration", r"[\u0a00-\u0a7f]"),
    "od-IN": Language("jyotirmayee_or_edtech", r"[\u0b00-\u0b7f]"),
    "en-IN": Language("simran_en_edtech", r"[A-Za-z]"),
}
