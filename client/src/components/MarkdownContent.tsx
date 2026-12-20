import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface MarkdownContentProps {
  content: string;
  className?: string;
}

function cleanContent(content: string): string {
  return content
    .replace(/\[S\d+(?:\s*,\s*S\d+)*\]/gi, '')
    .replace(/[ \t]+([.,;:!?])/g, '$1')
    .replace(/^([ \t]*[-*+]\s+)\s+/gm, '$1')
    .replace(/[ \t]{2,}/g, ' ')
    .trim();
}

export function MarkdownContent({ content, className = '' }: MarkdownContentProps) {
  return (
    <div className={`ai-markdown ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer">
              {children}
            </a>
          ),
        }}
      >
        {cleanContent(content)}
      </ReactMarkdown>
    </div>
  );
}
