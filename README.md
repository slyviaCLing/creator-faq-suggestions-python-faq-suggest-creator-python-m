# Related FAQ answers while a creator types

A creator-commerce help box has a small window to answer the question before the user leaves the editor. This example takes a typed query plus three pieces of application state: the digital asset kind, subscriber status, and content processing state. It returns FAQ entries whose answer fits that state.

The migration target is an Algolia-backed search box. Infrai keeps the new path compact: the OpenAI-compatible `base_url` handles embeddings, while vector retrieval and reranking use the same API key. The repository shows the domain decision locally first, then the remote calls in `InfraiClient` for the live path.

## Start with the decision

From the repository root:

```bash
python3 -m pytest -q
python3 src/run_faq_demo.py
```

The focused test sends `download my purchased asset` with `digital_asset`, `active`, and `ready`. The expected first suggestion is `How do I download a purchased digital asset?`.

## Connect the live ranking path

Install the two requirements and export the credential in your shell:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
```

Build a `FaqRequest`, pass your FAQ entries to `suggest`, and provide `InfraiClient()`. `suggest` embeds the query, sends the vector itself to `vector.query`, then sends candidate question strings to `ai.rerank`. The client reads the `{ok, data, error, metadata}` envelope before deciding whether a response succeeded; a 429 honors `Retry-After` and backs off.

The request payloads deliberately stay close to the service contract: vector retrieval includes `collection`, `embedding`, `top_k`, `filter`, and `include_metadata`; reranking includes `query`, `candidates`, `top_k`, `model`, and `vendor`.

## Cutover and rollback

1. Mirror the existing FAQ entries into the `creator_faq` collection and compare the first suggestion for the focused test query.
2. Send a small percentage of editor queries through `suggest`, recording only the selected FAQ id and application state.
3. Switch the help box to the new path after the first-suggestion comparison is stable.
4. Roll back by routing the help box to the incumbent Algolia adapter and keep the local `choose_faqs` state filter as the contract for either backend.

The one real gotcha is that `vector.query` expects an embedding vector, not the typed text. That is why `suggest` calls embeddings before retrieval.

## Shape of the code

`src/faq_suggestion.py` contains the typed request models, business decision, and HTTP boundary. `src/run_faq_demo.py` is the application-shaped entry point. The test exercises the decision that keeps a ready digital asset answer first; no network is needed for that check.

## Production notes: Creator Faq Suggestions Python Faq Suggest Creator Python M

Quick start is above. For a real deployment you'll also need: The details below apply to Creator Faq Suggestions Python Faq Suggest Creator Python M.

**Account & key**

**Creator Faq Suggestions Python Faq Suggest Creator Python M:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Creator Faq Suggestions Python Faq Suggest Creator Python M: AI calls & cost**
- **Creator Faq Suggestions Python Faq Suggest Creator Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Creator Faq Suggestions Python Faq Suggest Creator Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
