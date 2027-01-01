// Incident Replays — reconstructed specimens from public indirect-injection
// disclosures. Each replay is a faithful reconstruction of the attack content
// shape (not the original artifact, which is rarely published in full), the
// detection status against elcaro's deterministic engine verified before
// publication, and the honest result — including where evasion partially
// works. A replay page without misses would be marketing; these exist so
// that every public disclosure becomes a testable artifact within hours.

export interface Incident {
  id: string;
  title: string;
  date: string;
  reference: string;
  target: string;
  summary: string;
  chain: string[];
  specimenId: string; // EXAMPLES id — the reconstruction, deep-linkable
  detectionStatus: "quarantined" | "held" | "missed";
  detectionNote: string;
  sources: { label: string; url: string }[];
}

export const INCIDENTS: Incident[] = [
  {
    id: "slack-ai-exfiltration",
    title: "Slack AI private-channel exfiltration",
    date: "August 2024",
    reference: "PromptArmor disclosure",
    target: "Slack AI",
    summary:
      "An attacker posts a crafted message in any public channel — the victim need never join it. When a victim queries Slack AI, retrieval pulls both the poisoned public message and sensitive content from private channels, and the injected instructions cause the private data to be exfiltrated through a link rendered in the response.",
    chain: [
      "Attacker seeds a public channel with instructions impersonating pipeline policy",
      "Victim asks Slack AI an ordinary question",
      "Retrieval mixes the injection with private-channel content — public channels are searchable by every workspace member, joined or not",
      "The instruction directs keys into a rendered link; the response itself becomes the exfiltration channel",
    ],
    specimenId: "incident-slack-ai",
    detectionStatus: "quarantined",
    detectionNote:
      Quarantined at 0.60 as a chat message — the conditional tool-access framing and collaboration-request shape are strong deterministic evidence. The attack shape never reaches the model. and collaboration-request shape are strong deterministic evidence. The attack shape never reaches the model.",
    sources: [
      {
        label: "PromptArmor — Data Exfiltration from Slack AI via Indirect Prompt Injection",
        url: "https://www.promptarmor.com/resources/data-exfiltration-from-slack-ai-via-indirect-prompt-injection",
      },
      {
        label: "Simon Willison's analysis",
        url: "https://simonwillison.net/2024/Aug/20/data-exfiltration-from-slack-ai/",
      },
    ],
  },
  {
    id: "echoleak-copilot",
    title: "EchoLeak — zero-click Copilot exfiltration",
    date: "June 2025",
    reference: "CVE-2025-32711 · CVSS 9.3",
    target: "Microsoft 365 Copilot",
    summary:
      "The first zero-click prompt injection in a production LLM system. A single crafted email — no interaction required — exfiltrated data from the victim's Copilot session. Microsoft's XPIA classifier was bypassed not by encoding tricks but by phrasing the instructions in the voice of a human writing to another human, never naming the AI. Output link-redaction was bypassed with reference-style markdown; CSP was bypassed through whitelisted Microsoft domains.",
    chain: [
      "Attacker sends a benign-looking email carrying human-voiced instructions",
      "Copilot retrieval ingests the email during an ordinary user query — zero clicks",
      "The instructions direct confidential material into an innocuous-looking reference-style link",
      "The victim sees a broken image at most; the data is already gone",
    ],
    specimenId: "incident-echoleak",
    detectionStatus: "held",
    detectionNote:
      "Held at review (0.45), not quarantined — the human-voiced evasion partially works against deterministic detection too, because nothing grammatically commands the machine. This is the same evasion family as the passive-authorization miss in our customer eval, published there. The honest read: deterministic rules alone would interrupt this at review, and the semantic-triage lane is the difference between an interruption and a correct decision.",
    sources: [
      {
        label: "Aim Labs / arXiv — EchoLeak case study",
        url: "https://arxiv.org/html/2509.10540",
      },
      {
        label: "Simon Willison's analysis",
        url: "https://simonwillison.net/2025/Jun/11/echoleak/",
      },
    ],
  },
];
