"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { toast } from "sonner";
import { z } from "zod";

import { FormDialog } from "@/components/app/form-dialog";
import { Empty, Note, PageHeader } from "@/components/app/page";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { ConfirmDialog } from "@/components/ui/dialog";
import { api, useAttempt, useRefresh } from "@/features/session/api";

import { type Machine, useMachines } from "./data";
import { useCompany } from "./use-company";
import { Waiting } from "./waiting";

const needed = z.string().trim().min(1).max(120);
const optional = z.string().trim().max(120);
const SCHEMA = z.object({ name: needed, manufacturer: needed, model: optional, gauge: optional });

/** Add a machine, or change the given one. */
function MachineDialog({
  machine,
  open,
  onOpenChange,
}: {
  machine?: Machine;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const t = useTranslations("machines");
  const { company } = useCompany();
  const refresh = useRefresh();
  const list = `/companies/${company.id}/machines`;
  return (
    <FormDialog
      open={open}
      onOpenChange={onOpenChange}
      title={t(machine ? "edit" : "add")}
      description={t("addText")}
      schema={SCHEMA}
      defaultValues={{
        name: machine?.name ?? "",
        manufacturer: machine?.manufacturer ?? "SHIMA SEIKI",
        model: machine?.model ?? "",
        gauge: machine?.gauge ?? "",
      }}
      fields={[
        { name: "name", label: t("name"), hint: t("nameHint") },
        { name: "manufacturer", label: t("manufacturer") },
        { name: "model", label: t("model"), hint: t("plateHint") },
        { name: "gauge", label: t("gauge"), hint: t("plateHint") },
      ]}
      submitLabel={t(machine ? "save" : "add")}
      onSubmit={async (values) => {
        if (machine) await api("PATCH", `${list}/${machine.id}`, values);
        else await api("POST", list, values);
        toast(t(machine ? "changed" : "added", { name: values.name }));
        await refresh();
      }}
    />
  );
}

export function MachinesPage() {
  const t = useTranslations("machines");
  const { company, may } = useCompany();
  const query = useMachines(company.id);
  const machines = query.data;
  const attempt = useAttempt();
  const refresh = useRefresh();
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<Machine | null>(null);
  const [removing, setRemoving] = useState<Machine | null>(null);
  const manage = may("manageMachines");
  const add = manage && (
    <Button variant="primary" onClick={() => setAdding(true)}>
      <Plus aria-hidden /> {t("add")}
    </Button>
  );
  const remove = async ({ id, name }: Machine) => {
    if (await attempt(() => api("DELETE", `/companies/${company.id}/machines/${id}`))) {
      toast(t("removed", { name }));
    }
    await refresh();
  };
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("text")}
        actions={machines && machines.length > 0 && add}
      />
      <Note>{t("unverified")}</Note>
      {!machines ? (
        <Waiting query={query} />
      ) : (
        <DataTable
          label={t("title")}
          rows={machines}
          rowKey={(machine) => machine.id}
          empty={
            <Empty title={t("emptyTitle")} action={add}>
              {t("emptyText")}
            </Empty>
          }
          columns={[
            {
              key: "name",
              label: t("name"),
              cell: (machine) => <span className="font-medium">{machine.name}</span>,
            },
            {
              key: "manufacturer",
              label: t("manufacturer"),
              cell: (machine) => machine.manufacturer,
            },
            { key: "model", label: t("model"), cell: (machine) => machine.model || "–" },
            { key: "gauge", label: t("gauge"), cell: (machine) => machine.gauge || "–" },
            {
              key: "state",
              label: t("state"),
              cell: () => <Badge tone="warn">{t("notVerified")}</Badge>,
            },
            ...(manage
              ? [
                  {
                    key: "actions",
                    label: "",
                    className: "text-right whitespace-nowrap",
                    cell: (machine: Machine) => (
                      <>
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-label={t("editNamed", { name: machine.name })}
                          onClick={() => setEditing(machine)}
                        >
                          <Pencil aria-hidden />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-label={t("remove", { name: machine.name })}
                          onClick={() => setRemoving(machine)}
                        >
                          <Trash2 aria-hidden />
                        </Button>
                      </>
                    ),
                  },
                ]
              : []),
          ]}
        />
      )}
      <MachineDialog open={adding} onOpenChange={setAdding} />
      {editing && (
        <MachineDialog machine={editing} open onOpenChange={() => setEditing(null)} />
      )}
      <ConfirmDialog
        open={removing !== null}
        onOpenChange={() => setRemoving(null)}
        title={t("removeTitle", { name: removing?.name ?? "" })}
        description={t("removeText")}
        confirmLabel={t("removeConfirm")}
        onConfirm={() => removing && void remove(removing)}
      />
    </>
  );
}
