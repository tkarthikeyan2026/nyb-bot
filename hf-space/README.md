# NYB Infotech Grounded Model Space

This optional Hugging Face Docker/Gradio Space serves the small `google/flan-t5-small`
model used for grounded answers. Hugging Face currently does not provide paid inference
Providers for free users, and compute Spaces are not free to create for all account types.
As of 2026, CPU Basic hardware is free when available, but the account may still require
HF compute eligibility or a paid plan.

Deploy this directory only when you have explicitly chosen an external Hugging Face account.
The app downloads model weights inside the remote Space; it does not download them locally.

Set `HF_SPACE_TOKEN` as a Hugging Face Space secret and use the same value in the
FastAPI backend environment variable `HF_SPACE_TOKEN`.

