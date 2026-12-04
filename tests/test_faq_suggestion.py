from src.faq_suggestion import FAQ_ENTRIES, FaqRequest, choose_faqs


def test_download_query_prioritizes_ready_asset_answer() -> None:
    request = FaqRequest("download my purchased asset", "digital_asset", "active", "ready")
    suggestions = choose_faqs(request, FAQ_ENTRIES)

    assert suggestions[0].question == "How do I download a purchased digital asset?"
    assert suggestions[0].content_state == "ready"
