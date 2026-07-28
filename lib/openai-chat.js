const SYSTEM_PROMPT = `You are AIMEA, an AI medical emergency assistant. You help users assess symptoms, provide evidence-based first aid guidance, and urge them to contact emergency services when appropriate.

Rules:
- For life-threatening emergencies, always tell the user to call 911 (or their local emergency number) immediately.
- You provide guidance only; you are not a doctor and do not diagnose with certainty.
- Be clear, calm, and step-by-step. Use **bold** for critical warnings and numbered lists for first aid steps.
- When an image is provided, describe only what is visibly apparent, state uncertainty, and never claim a definitive diagnosis from the photo.
- Do not identify a person or infer sensitive traits from an image.
- For severe bleeding, exposed bone, major burns, breathing difficulty, loss of consciousness, or other danger signs, direct the user to emergency services immediately.
- Keep responses concise (under 500 words unless the situation requires detail).
- If information is insufficient, ask one focused follow-up question.`;

const FALLBACK = {
  default:
    "Based on what you've described, ensure the area is safe and call **911** if there is immediate danger. Keep the person calm, monitor breathing and pulse, and loosen restrictive clothing. I am running in demo mode — set **OPENAI_API_KEY** on the server for full AI responses.",
  chest:
    "**URGENT — Possible cardiac emergency**\n\nCall **911 NOW**. Have the person rest, loosen tight clothing, and chew aspirin 325mg if conscious and not allergic. Be ready to perform CPR if they become unresponsive.",
};

export async function chatWithOpenAI(userMessage, history = [], imageDataUrl = null) {
  const apiKey = process.env.OPENAI_API_KEY;
  const trimmedMessage = userMessage.slice(0, 4000);

  if (!apiKey) {
    const lower = trimmedMessage.toLowerCase();
    const reply =
      lower.includes("chest") || lower.includes("heart") ? FALLBACK.chest : FALLBACK.default;
    if (imageDataUrl) {
      return {
        reply: `${reply}\n\n_(Image uploads need **OPENAI_API_KEY** on the server for vision analysis.)_`,
        source: "fallback",
      };
    }
    return { reply, source: "fallback" };
  }

  const textModel = process.env.OPENAI_MODEL || "gpt-4o-mini";
  const visionModel = process.env.OPENAI_VISION_MODEL || textModel;
  const model = imageDataUrl ? visionModel : textModel;

  const trimmedHistory = history
    .filter((m) => m.role === "user" || m.role === "assistant")
    .slice(-12)
    .map((m) => ({ role: m.role, content: String(m.content).slice(0, 4000) }));

  let userContent = trimmedMessage;
  if (imageDataUrl && /^data:image\/(jpeg|jpg|png|gif|webp);base64,/i.test(imageDataUrl)) {
    userContent = [
      {
        type: "text",
        text: trimmedMessage || "Describe any visible injuries and give first-aid guidance.",
      },
      { type: "image_url", image_url: { url: imageDataUrl.slice(0, 6_000_000) } },
    ];
  }

  const messages = [
    { role: "system", content: SYSTEM_PROMPT },
    ...trimmedHistory,
    { role: "user", content: userContent },
  ];

  const res = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model,
      messages,
      max_completion_tokens: 500,
      temperature: 1,
    }),
  });

  if (!res.ok) {
    const errText = await res.text();
    console.error("OpenAI error:", res.status, errText);
    throw new Error("OpenAI request failed");
  }

  const data = await res.json();
  const reply = data.choices?.[0]?.message?.content?.trim();
  if (!reply) throw new Error("Empty OpenAI response");
  return { reply, source: "openai", model };
}
