import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";

/** Render untrusted evidence locally. Links and image descriptions are inert text. */
export default function ReviewMarkdown({ text }: { text: string }) {
  return (
    <Markdown
      skipHtml
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[
        [
          rehypeKatex,
          {
            trust: false,
            strict: "warn",
            maxExpand: 100,
            maxSize: 10,
            throwOnError: false,
          },
        ],
      ]}
      urlTransform={() => ""}
      components={{
        a: ({ children }) => <span>{children}</span>,
        img: ({ alt }) => <span>{alt}</span>,
        input: ({ checked }) => <span>{checked ? "[x]" : "[ ]"}</span>,
      }}
    >
      {text}
    </Markdown>
  );
}
