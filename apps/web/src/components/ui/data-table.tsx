"use client";

import { ArrowDown, ArrowUp, ChevronsUpDown, Search } from "lucide-react";
import { useTranslations } from "next-intl";
import { type ReactNode, useState } from "react";

import { Input } from "./field";

export type Column<Row> = {
  key: string;
  label: string;
  cell: (row: Row) => ReactNode;
  /** Makes the column sortable. */
  sort?: (row: Row) => string | number;
  className?: string;
};

type DataTableProps<Row> = {
  label: string;
  columns: Column<Row>[];
  rows: Row[];
  rowKey: (row: Row) => string;
  /** Text to search in. Leave out for a table without search. */
  search?: (row: Row) => string;
  empty: ReactNode;
};

export function DataTable<Row>({ label, columns, rows, rowKey, search, empty }: DataTableProps<Row>) {
  const t = useTranslations("table");
  const [query, setQuery] = useState("");
  const [sorting, setSorting] = useState<{ key: string; down: boolean } | null>(null);

  if (rows.length === 0) return <>{empty}</>;

  const wanted = query.trim().toLocaleLowerCase();
  const shown =
    search && wanted ? rows.filter((row) => search(row).toLocaleLowerCase().includes(wanted)) : [...rows];
  const sort = columns.find((column) => column.key === sorting?.key)?.sort;
  if (sort && sorting) {
    shown.sort((a, b) => {
      const [x, y] = [sort(a), sort(b)];
      const order =
        typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y));
      return sorting.down ? -order : order;
    });
  }

  return (
    <div className="rounded-lg border border-line bg-surface">
      {search && (
        <div className="relative border-b border-line p-3">
          <Search aria-hidden className="absolute top-1/2 left-5.5 size-4 -translate-y-1/2 text-ink-muted" />
          <Input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t("search")}
            aria-label={`${t("search")}: ${label}`}
            className="max-w-xs pl-8"
          />
        </div>
      )}
      <div className="relative overflow-x-auto">
        <table className="w-full text-left text-sm" aria-label={label}>
          <thead className="border-b border-line text-ink-muted">
            <tr>
              {columns.map((column) => {
                const active = sorting?.key === column.key;
                const Icon = !active ? ChevronsUpDown : sorting.down ? ArrowDown : ArrowUp;
                return (
                  <th
                    key={column.key}
                    scope="col"
                    className="px-4 py-2.5 font-medium whitespace-nowrap"
                    aria-sort={active ? (sorting.down ? "descending" : "ascending") : undefined}
                  >
                    {column.sort ? (
                      <button
                        type="button"
                        className="inline-flex items-center gap-1 hover:text-ink"
                        onClick={() => setSorting({ key: column.key, down: active && !sorting.down })}
                      >
                        {column.label}
                        <Icon aria-hidden className="size-3.5" />
                      </button>
                    ) : (
                      column.label || <span className="sr-only">{t("actions")}</span>
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {shown.map((row) => (
              <tr key={rowKey(row)} className="border-b border-line last:border-0 hover:bg-canvas">
                {columns.map((column) => (
                  <td key={column.key} className={`px-4 py-3 ${column.className ?? ""}`}>
                    {column.cell(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {shown.length === 0 && (
        <p className="px-4 py-8 text-center text-sm text-ink-muted">{t("noMatch", { query })}</p>
      )}
    </div>
  );
}
