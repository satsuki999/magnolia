"use client";

import type { ReactNode } from "react";

const WIKI = /\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]/g;

interface Props {
  body: string;
  onOpenLink: (target: string) => void;
}

/** Rendu Markdown volontairement limité : le texte du coffre n'est jamais injecté en HTML. */
export function MarkdownNote({ body, onOpenLink }: Props) {
  return (
    <article className="space-y-3 leading-6">
      {blocksOf(stripFrontmatter(body)).map((block, index) => (
        <Block key={index} block={block} onOpenLink={onOpenLink} />
      ))}
    </article>
  );
}

function Block({
  block,
  onOpenLink,
}: {
  block: { kind: string; text: string };
  onOpenLink: (target: string) => void;
}) {
  if (block.kind === "code") {
    return (
      <pre className="border-line bg-forest overflow-x-auto rounded-md border p-3 text-xs">{block.text}</pre>
    );
  }
  if (block.kind === "h1" || block.kind === "h2" || block.kind === "h3") {
    const Tag = block.kind === "h1" ? "h2" : block.kind === "h2" ? "h3" : "h4";
    return <Tag className="font-semibold">{inline(block.text, onOpenLink)}</Tag>;
  }
  if (block.kind === "ul") {
    return (
      <ul className="list-disc space-y-1 pl-5">
        {block.text.split("\n").map((line, index) => (
          <li key={index}>{inline(line, onOpenLink)}</li>
        ))}
      </ul>
    );
  }
  return <p>{inline(block.text, onOpenLink)}</p>;
}

function inline(text: string, onOpenLink: (target: string) => void): ReactNode[] {
  const nodes: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(WIKI)) {
    const start = match.index ?? 0;
    if (start > last) nodes.push(text.slice(last, start));
    const target = match[1]?.trim();
    if (!target) continue;
    nodes.push(
      <button
        key={`${target}-${start}`}
        type="button"
        onClick={() => onOpenLink(target)}
        className="text-lavender cursor-pointer underline"
      >
        {match[2]?.trim() || target}
      </button>,
    );
    last = start + match[0].length;
  }
  if (last < text.length) nodes.push(text.slice(last));
  return nodes;
}

function stripFrontmatter(body: string) {
  if (!body.startsWith("---")) return body;
  const end = body.indexOf("\n---", 3);
  return end < 0 ? body : body.slice(end + 4).replace(/^\n/, "");
}

function blocksOf(body: string) {
  const blocks: { kind: string; text: string }[] = [];
  const lines = body.replaceAll("\r\n", "\n").split("\n");
  let paragraph: string[] = [];
  let list: string[] = [];
  let code: string[] | null = null;

  const flushParagraph = () => {
    if (paragraph.length) blocks.push({ kind: "p", text: paragraph.join(" ") });
    paragraph = [];
  };
  const flushList = () => {
    if (list.length) blocks.push({ kind: "ul", text: list.join("\n") });
    list = [];
  };

  for (const line of lines) {
    if (code) {
      if (line.startsWith("```")) {
        blocks.push({ kind: "code", text: code.join("\n") });
        code = null;
      } else {
        code.push(line);
      }
      continue;
    }
    if (line.startsWith("```")) {
      flushParagraph();
      flushList();
      code = [];
      continue;
    }
    const heading = /^(#{1,3})\s+(.+)$/.exec(line);
    if (heading?.[1] && heading[2]) {
      flushParagraph();
      flushList();
      blocks.push({ kind: `h${heading[1].length}`, text: heading[2] });
      continue;
    }
    if (/^[-*]\s+/.test(line)) {
      flushParagraph();
      list.push(line.replace(/^[-*]\s+/, ""));
      continue;
    }
    if (line.trim() === "") {
      flushParagraph();
      flushList();
      continue;
    }
    flushList();
    paragraph.push(line.trim());
  }
  if (code) blocks.push({ kind: "code", text: code.join("\n") });
  flushParagraph();
  flushList();
  return blocks;
}
