"use client";
import { useCallback, useEffect, useRef } from "react";
import { usePresentationDraft } from "./presentation-provider";

type Control = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;
const controls = (form: HTMLFormElement) =>
  Array.from(form.elements).filter(
    (item): item is Control =>
      item instanceof HTMLInputElement ||
      item instanceof HTMLSelectElement ||
      item instanceof HTMLTextAreaElement,
  );
const snapshot = (form: HTMLFormElement) =>
  controls(form).map((item) => ({
    value: item.value,
    checked: item instanceof HTMLInputElement ? item.checked : false,
  }));

/** Observe local form edits only. The existing validated submit handler remains
 * the sole writer; it must call complete(true) only on a confirmed response. */
export function usePresentationForm({
  label,
  proof,
  discard,
}: {
  label: string;
  proof: () => string | null;
  discard?: () => void;
}) {
  const formRef = useRef<HTMLFormElement | null>(null);
  const baseline = useRef<ReturnType<typeof snapshot> | null>(null);
  const saving = useRef<((success: boolean) => void) | null>(null);
  const attachForm = useCallback((node: HTMLFormElement | null) => {
    formRef.current = node;
    if (!baseline.current && node) baseline.current = snapshot(node);
  }, []);
  useEffect(
    () => () => {
      saving.current?.(false);
      saving.current = null;
    },
    [],
  );
  function complete(success: boolean) {
    if (success && formRef.current)
      baseline.current = snapshot(formRef.current);
    const resolve = saving.current;
    saving.current = null;
    resolve?.(success);
  }
  usePresentationDraft({
    label,
    proof,
    dirty: () =>
      !!formRef.current &&
      !!baseline.current &&
      JSON.stringify(snapshot(formRef.current)) !==
        JSON.stringify(baseline.current),
    save: () => {
      const form = formRef.current;
      if (
        !form ||
        saving.current ||
        form.querySelector("fieldset:disabled") ||
        !form.reportValidity()
      )
        return Promise.resolve(false);
      return new Promise<boolean>((resolve) => {
        saving.current = resolve;
        form.requestSubmit();
      });
    },
    discard: () => {
      if (discard) discard();
      else if (formRef.current && baseline.current)
        controls(formRef.current).forEach((item, index) => {
          const old = baseline.current?.[index];
          if (!old) return;
          item.value = old.value;
          if (item instanceof HTMLInputElement) item.checked = old.checked;
        });
    },
  });
  return { bindForm: attachForm, complete };
}
