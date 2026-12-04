from faq_suggestion import FAQ_ENTRIES, FaqRequest, choose_faqs


def main() -> None:
    request = FaqRequest("download my purchased asset", "digital_asset", "active", "ready")
    for entry in choose_faqs(request, FAQ_ENTRIES):
        print(entry.question)


if __name__ == "__main__":
    main()
