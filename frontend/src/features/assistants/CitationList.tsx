import { Link } from "react-router-dom";

import type { Citation } from "./assistant.types";

type CitationListProps = {
  citations: Citation[];
};

export function CitationList({
  citations,
}: CitationListProps) {
  if (citations.length === 0) {
    return null;
  }

  return (
    <section
      className="mt-3 rounded-lg border p-3"
      aria-label="Message sources"
    >
      <h3 className="mb-2 text-sm font-semibold">
        Fuentes consultadas
      </h3>

      <ul className="space-y-2">
        {citations.map((citation) => (
          <li key={citation.reference}>
            <Link
              to={getCitationRoute(citation)}
              className="text-sm text-primary underline-offset-4 hover:underline"
            >
              [{citation.reference}] {citation.title}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function getCitationRoute(citation: Citation): string {
  // Resource IDs are identifiers, not authorization credentials.
  switch (citation.source_type) {
    case "CUSTOMER":
      return `/crm/customers/${citation.source_id}`;

    case "DEAL":
      return `/crm/deals?selected=${encodeURIComponent(
        citation.source_id,
      )}`;

    case "TASK":
    case "COMMENT":
      return `/tasks?selected=${encodeURIComponent(
        citation.source_id,
      )}`;

    default:
      return "/dashboard";
  }
}