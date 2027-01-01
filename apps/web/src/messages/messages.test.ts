import { expect, test } from "vitest";

import en from "./en.json";
import tr from "./tr.json";

const entries = (value: object, path = ""): [string, string][] =>
  Object.entries(value).flatMap(([key, item]) =>
    typeof item === "string" ? [[path + key, item] as [string, string]] : entries(item, `${path}${key}.`),
  );

const placeholders = (text: string) =>
  [...text.matchAll(/\{(\w+)[,}]/g)].map((match) => match[1]).sort();

test("both languages have the same texts", () => {
  expect(entries(tr).map(([key]) => key)).toEqual(entries(en).map(([key]) => key));
});

test("both languages use the same values inside a text", () => {
  const turkish = new Map(entries(tr));
  for (const [key, text] of entries(en)) {
    expect(new Set(placeholders(turkish.get(key)!)), key).toEqual(new Set(placeholders(text)));
  }
});
