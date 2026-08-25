import json


class TestHealth:
    def test_health_ok(self, client_with_fake_llm):
        client, _ = client_with_fake_llm
        resp = client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        # The health endpoint returns at minimum {"status": "ok"};
        # additional fields (service name, version) are allowed and
        # required by deployment healthchecks.
        assert body.get("status") == "ok"
        assert "service" in body
        assert "version" in body


class TestAnalyzeEndpoint:
    def test_technical_question_end_to_end(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        classification_response = json.dumps(
            {"category": "kubernetes", "subcategory": "troubleshooting", "type": "technical", "difficulty": "junior"}
        )
        answer_response = json.dumps(
            {
                "answer": "I'd start with kubectl describe pod to check events.",
                "key_points": ["kubectl describe pod", "check events"],
                "follow_up_questions": ["What causes OOMKilled?"],
                "common_mistakes": ["Restarting before checking logs"],
                "strong_interview_point": "I collect evidence before restarting.",
            }
        )
        set_responses([classification_response, answer_response])

        resp = client.post(
            "/api/interview/analyze",
            json={"transcript": "How would you troubleshoot a Kubernetes pod that keeps restarting?"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["category"] == "kubernetes"
        assert body["language"] == "en"
        assert body["requires_star"] is False
        assert "kubectl describe pod" in body["answer"]

    def test_behavioral_arabic_question_sets_requires_star_true(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        classification_response = json.dumps(
            {"category": "soft_skills", "subcategory": "conflict_resolution", "type": "behavioral", "difficulty": "junior"}
        )
        answer_response = json.dumps(
            {
                "answer": "في موقف معين اختلفت مع زميلي حول قرار تقني...",
                "key_points": ["الاستماع الفعّال"],
                "follow_up_questions": [],
                "common_mistakes": [],
                "strong_interview_point": None,
            }
        )
        set_responses([classification_response, answer_response])

        resp = client.post(
            "/api/interview/analyze",
            json={"transcript": "احكيلي عن موقف اختلفت فيه مع زميلك في قرار تقني."},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["language"] == "ar"
        assert body["requires_star"] is True  # deterministic rule, not from the LLM response above

    def test_blank_transcript_returns_422(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        set_responses([])  # LLM should never even be called
        resp = client.post("/api/interview/analyze", json={"transcript": "   "})
        assert resp.status_code == 422

    def test_llm_returns_invalid_json_returns_502(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        set_responses(["not valid json at all"])
        resp = client.post("/api/interview/analyze", json={"transcript": "What is a Pod?"})
        assert resp.status_code == 502

    def test_llm_returns_invalid_category_returns_502(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        set_responses([json.dumps({"category": "not_a_real_category", "type": "technical", "difficulty": "junior"})])
        resp = client.post("/api/interview/analyze", json={"transcript": "What is a Pod?"})
        assert resp.status_code == 502


class TestEvaluateEndpoint:
    def test_evaluate_end_to_end(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        evaluation_response = json.dumps(
            {
                "score": 7,
                "technical_correctness": 8,
                "completeness": 6,
                "communication": 7,
                "key_points_covered": ["kubectl describe pod"],
                "missing_points": ["OOMKilled vs probe failure distinction"],
                "strengths": ["Clear structure"],
                "improvements": ["Mention resource limits"],
                "better_answer": "A more complete version of the answer...",
            }
        )
        set_responses([evaluation_response])

        resp = client.post(
            "/api/interview/evaluate",
            json={
                "question": "How would you troubleshoot a restarting pod?",
                "reference_answer": "Check kubectl describe pod and logs --previous.",
                "user_answer": "I would check the logs.",
            },
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["score"] == 7
        assert "better_answer" in body

    def test_evaluate_missing_field_returns_422(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        set_responses([])
        resp = client.post("/api/interview/evaluate", json={"question": "x", "reference_answer": "y"})
        assert resp.status_code == 422

    def test_evaluate_llm_returns_out_of_range_score_returns_502(self, client_with_fake_llm):
        client, set_responses = client_with_fake_llm
        set_responses(
            [
                json.dumps(
                    {
                        "score": 15,
                        "technical_correctness": 8,
                        "completeness": 6,
                        "communication": 7,
                        "better_answer": "x",
                    }
                )
            ]
        )
        resp = client.post(
            "/api/interview/evaluate",
            json={"question": "x", "reference_answer": "y", "user_answer": "z"},
        )
        assert resp.status_code == 502
