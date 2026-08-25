from app.models.enums import Language
from app.services.language_detector import arabic_character_ratio, detect_response_language


class TestArabicCharacterRatio:
    def test_pure_arabic(self):
        assert arabic_character_ratio("مرحبا كيف حالك اليوم") == 1.0

    def test_pure_english(self):
        assert arabic_character_ratio("hello how are you today") == 0.0

    def test_empty_string(self):
        assert arabic_character_ratio("") == 0.0

    def test_only_punctuation_and_numbers(self):
        # No letters at all -> ratio is defined as 0.0, not a divide-by-zero error.
        assert arabic_character_ratio("123 !!! ---") == 0.0

    def test_mixed_roughly_half(self):
        ratio = arabic_character_ratio("kubectl احكيلي عن pod")
        assert 0.2 < ratio < 0.8


class TestDetectResponseLanguageWhisperPrimary:
    """Whisper is the primary signal whenever it's available and usable."""

    def test_whisper_ar_wins_even_over_english_heavy_text(self):
        # Whisper heard Arabic speech; the transcript happens to contain a
        # long English technical term. Whisper should still win.
        text = "هتعمل إيه لو الـ Pod دخل CrashLoopBackOff؟"
        assert detect_response_language(text, whisper_language="ar") == Language.AR

    def test_whisper_en_wins_even_over_arabic_heavy_text(self):
        # Defensive case: if Whisper confidently says English, trust it even
        # if the transcript text itself looks mostly Arabic (e.g. noisy STT).
        text = "مرحبا كيف حالك اليوم"
        assert detect_response_language(text, whisper_language="en") == Language.EN

    def test_whisper_locale_variants_normalize_correctly(self):
        assert detect_response_language("test", whisper_language="en-US") == Language.EN
        assert detect_response_language("test", whisper_language="AR") == Language.AR

    def test_whisper_hint_used_regardless_of_ratio_band(self):
        # Pure English text but Whisper (hypothetically) reports Arabic —
        # Whisper still wins; it's the primary signal by design.
        text = "How would you troubleshoot a Kubernetes pod?"
        assert detect_response_language(text, whisper_language="ar") == Language.AR


class TestDetectResponseLanguageFallback:
    """No usable Whisper hint -> falls back to the Arabic-character-ratio heuristic."""

    def test_pure_arabic_question_no_hint(self):
        text = "احكيلي عن موقف اختلفت فيه مع زميلك في قرار تقني."
        assert detect_response_language(text) == Language.AR

    def test_pure_english_question_no_hint(self):
        text = "How would you troubleshoot a Kubernetes pod that keeps restarting?"
        assert detect_response_language(text) == Language.EN

    def test_unrecognized_whisper_code_falls_back_to_ratio(self):
        text = "How would you troubleshoot a Kubernetes pod?"
        assert detect_response_language(text, whisper_language="fr") == Language.EN

    def test_arabic_with_heavy_technical_terms_and_no_hint_can_lean_english(self):
        # Documents a known, acceptable edge case of the ratio fallback: without
        # a Whisper hint, a short Arabic sentence dominated by one long English
        # technical term can fall on the English side of the 0.5 lean. This is
        # exactly why Whisper is now the primary signal — this fallback only
        # triggers when no Whisper hint is available at all.
        text = "هتعمل إيه لو الـ Pod دخل CrashLoopBackOff؟"
        assert detect_response_language(text) == Language.EN

    def test_empty_transcript_no_hint_defaults_to_english(self):
        assert detect_response_language("") == Language.EN
