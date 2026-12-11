import type { Word } from "./normalize.js";

function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object";
}

function finite(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function timedWord(word: unknown, minimumStart: number): Word {
  if (!record(word)) throw new Error("Invalid Cohere word timing.");
  const { word: text, start, end } = word;
  if (typeof text !== "string" || !text.trim() || !finite(start) || !finite(end)) {
    throw new Error("Invalid Cohere word timing.");
  }
  if (start < minimumStart || end <= start) throw new Error("Invalid Cohere word timing.");
  return { text, start, end };
}

const unaligned = /^[\p{P}\p{S}\s]$/u;
const missingText = "Cohere word timing does not match the decoded text.";

function restoreText(text: string, words: Word[]): Word[] {
  const characters = [...text.normalize("NFC")];
  let offset = 0;
  for (const word of words) {
    const from = offset;
    for (const character of word.text.normalize("NFC").replace(/\s/gu, "")) {
      while (characters[offset] !== character && unaligned.test(characters[offset] ?? "")) offset++;
      if (characters[offset++] !== character) throw new Error(missingText);
    }
    word.text = characters.slice(from, offset).join("").trim();
  }
  const trailing = characters.slice(offset);
  if (!trailing.every((character) => unaligned.test(character))) throw new Error(missingText);
  const last = words.at(-1);
  if (last) last.text += trailing.join("").trimEnd();
  return words;
}

function parseSegment(value: unknown, minimumStart: number): Word[] {
  if (!record(value) || typeof value.text !== "string") throw new Error("Invalid Cohere segment.");
  if (!value.text.trim()) return [];
  if (!Array.isArray(value.words) || value.words.length === 0) {
    if ([...value.text].every((character) => unaligned.test(character))) return [];
    throw new Error("Cohere returned speech without native word timing.");
  }
  const words: Word[] = [];
  for (const word of value.words) words.push(timedWord(word, words.at(-1)?.start ?? minimumStart));
  return restoreText(value.text, words);
}

export function cohereWords(output: unknown): Word[] {
  if (!record(output) || !Array.isArray(output.segments)) throw new Error("Invalid Cohere output.");
  const words: Word[] = [];
  for (const segment of output.segments) {
    for (const word of parseSegment(segment, words.at(-1)?.start ?? 0)) words.push(word);
  }
  return words;
}
