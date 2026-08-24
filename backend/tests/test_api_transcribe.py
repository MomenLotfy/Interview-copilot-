import io

from app.services.whisper_transcriber import TranscriptionError


class TestTranscribeEndpoint:
    def test_successful_transcription(self, client_with_fake_transcriber):
        client, set_result, _ = client_with_fake_transcriber
        set_result("What is a Pod?", "en")

        resp = client.post(
            "/api/interview/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body == {"transcript": "What is a Pod?", "whisper_language": "en"}

    def test_arabic_transcription(self, client_with_fake_transcriber):
        client, set_result, _ = client_with_fake_transcriber
        set_result("ما هو الـ Pod؟", "ar")

        resp = client.post(
            "/api/interview/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert resp.status_code == 200
        assert resp.json()["whisper_language"] == "ar"

    def test_empty_audio_file_returns_422(self, client_with_fake_transcriber):
        client, set_result, _ = client_with_fake_transcriber
        set_result("should not be reached", "en")

        resp = client.post(
            "/api/interview/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b""), "audio/webm")},
        )

        assert resp.status_code == 422

    def test_transcription_error_returns_502_not_crash(self, client_with_fake_transcriber):
        client, _, set_error = client_with_fake_transcriber
        set_error(TranscriptionError("silent audio, no speech detected"))

        resp = client.post(
            "/api/interview/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert resp.status_code == 502
        assert "silent audio" in resp.json()["detail"]

    def test_oversized_file_returns_413(self, client_with_fake_transcriber, monkeypatch):
        client, set_result, _ = client_with_fake_transcriber
        set_result("should not be reached", "en")

        import app.main as main_module

        monkeypatch.setattr(main_module.settings, "max_upload_bytes", 10)  # 10 bytes — trivially exceeded

        resp = client.post(
            "/api/interview/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b"this is definitely more than ten bytes"), "audio/webm")},
        )

        assert resp.status_code == 413

    def test_missing_file_returns_422(self, client_with_fake_transcriber):
        client, set_result, _ = client_with_fake_transcriber
        set_result("should not be reached", "en")

        resp = client.post("/api/interview/transcribe")

        assert resp.status_code == 422
