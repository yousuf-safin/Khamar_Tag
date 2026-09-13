/**
 * Strings live in `messages/`, not in components.
 *
 * The app ships English labels with Bangla alongside wherever a farmer reads
 * rather than skims — the prototype's pattern, kept. `t()` resolves a dotted
 * key against en.json; `bn()` gets the Bangla for the same key, which
 * components render in the Hind Siliguri face next to the English.
 */

import bnMessages from "@/messages/bn.json";
import enMessages from "@/messages/en.json";

type Tree = { [key: string]: string | Tree };

function lookup(tree: Tree, path: string): string | undefined {
  let node: string | Tree | undefined = tree;
  for (const part of path.split(".")) {
    if (typeof node !== "object" || node === null) return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

export function t(key: string): string {
  return lookup(enMessages as Tree, key) ?? key;
}

export function bn(key: string): string {
  return lookup(bnMessages as Tree, key) ?? "";
}

/** English label with its Bangla beside it, as the prototype writes forms. */
export function Bilingual({ k }: { k: string }) {
  const bangla = bn(k);
  return (
    <>
      {t(k)}
      {bangla ? <span className="bn text-soft font-normal"> ({bangla})</span> : null}
    </>
  );
}
