"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { components } from "@fincopilot/api-client";
import { useWorkspaces } from "@/components/workspace-provider";
import { checkResponse, createWorkspace, createWorkspacePair, csrfHeaders, workspaceApi } from "@/lib/workspaces";

type Mode = "personal" | "household" | "business" | "both";
type Profile = components["schemas"]["DemoProfile"];
const choices = ["Understand spending", "Review obligations", "Plan cash reserves"] as const;

export function OnboardingJourney() {
  const router = useRouter();
  const { tenantScope, isCurrent, reload, status } = useWorkspaces();
  const [mode, setMode] = useState<Mode>("personal");
  const [personalName, setPersonalName] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [step, setStep] = useState<"workspace" | "demo">("workspace");
  const [interests, setInterests] = useState<string[]>([]);
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [persona, setPersona] = useState<Profile["key"]>("salaried");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    if (status === "ready")
      void workspaceApi(tenantScope).GET("/api/v1/demo/profiles", {
        cache: "no-store", signal: controller.signal,
      }).then(({ data, response }) => {
        if (!data) checkResponse(response.status);
        if (!controller.signal.aborted && isCurrent()) setProfiles(data!);
      }).catch(() => {
        if (!controller.signal.aborted) setError("Demo profiles are unavailable. You can continue without a demo.");
      });
    return () => controller.abort();
  }, [status, tenantScope, isCurrent]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const personal = { name: personalName.trim(), type: mode === "household" ? "household" as const : "personal" as const };
      const business = { name: businessName.trim(), type: "business" as const };
      const rows = mode === "both" ? await createWorkspacePair(tenantScope, personal, business)
        : [await createWorkspace(tenantScope, mode === "business" ? business : personal)];
      if (!isCurrent()) return;
      await reload(rows[0].id);
      if (isCurrent()) setStep("demo");
    } catch {
      if (isCurrent()) setError("Workspace creation could not be confirmed. Reload your workspaces before retrying.");
    } finally {
      setBusy(false);
    }
  }

  async function activate() {
    setBusy(true);
    setError("");
    try {
      const result = await workspaceApi(tenantScope).POST("/api/v1/demo/activate", {
        headers: await csrfHeaders(tenantScope),
        body: { persona, months: 3, seed: 1, income_minor: 400000, expense_minor: 200000,
          reference_date: new Date().toISOString().slice(0, 10),
          consent_version: "phase0-synthetic-v1", version: "synthetic-v1" },
        signal: AbortSignal.timeout(15000),
      });
      if (!result.data) checkResponse(result.response.status);
      if (!isCurrent()) return;
      await reload(result.data!.workspace_ids[0]);
      if (isCurrent()) router.push("/today");
    } catch {
      if (isCurrent()) setError("Synthetic activation could not be confirmed. Retry or continue without it.");
    } finally {
      setBusy(false);
    }
  }

  if (step === "demo") return <section className="panel settings-form onboarding-journey">
    <span className="badge preview-badge">Synthetic development</span>
    <h2>Explore your demo</h2>
    <p>Select goals and interests for this onboarding visit. They are not saved or used as financial advice.</p>
    <fieldset className="onboarding-interests">
      <legend>What would you like to explore?</legend>
      {choices.map((choice) => <label key={choice}>
        <input type="checkbox" checked={interests.includes(choice)} onChange={(event) =>
          setInterests((old) => event.target.checked ? [...old, choice] : old.filter((item) => item !== choice))} />
        {choice}
      </label>)}
    </fieldset>
    <label htmlFor="onboarding-persona">Synthetic demo profile</label>
    <select id="onboarding-persona" value={persona} onChange={(event) => setPersona(event.target.value as Profile["key"])}>
      {profiles.map((profile) => <option value={profile.key} key={profile.key}>{profile.label}</option>)}
    </select>
    <p className="small-note">Profiles create their own sample workspaces and may add both Personal and Business contexts.</p>
    {error && <p role="alert">{error}</p>}
    <div className="onboarding-actions">
      <button type="button" disabled={busy || !profiles.length || status !== "ready"} onClick={() => void activate()}>
        {busy ? "Activating…" : "Activate synthetic demo"}
      </button>
      <button type="button" disabled={busy} onClick={() => router.push("/today")}>Continue without demo</button>
    </div>
  </section>;

  const needsPersonal = mode !== "business";
  const needsBusiness = mode === "business" || mode === "both";
  return <form className="panel settings-form onboarding-journey" onSubmit={(event) => void create(event)}>
    <span className="badge preview-badge">Synthetic development</span>
    <h2>Choose your workspace</h2>
    <p>Start with Personal, Household, Business or Both. Only Owner operations are available.</p>
    <label htmlFor="onboarding-mode">Financial context</label>
    <select id="onboarding-mode" value={mode} onChange={(event) => setMode(event.target.value as Mode)}>
      <option value="personal">Personal</option>
      <option value="household">Household</option>
      <option value="business">Business</option>
      <option value="both">Personal and Business</option>
    </select>
    {needsPersonal && <>
      <label htmlFor="onboarding-personal-name">{mode === "household" ? "Household" : "Personal"} workspace name</label>
      <input id="onboarding-personal-name" value={personalName} onChange={(event) => setPersonalName(event.target.value)}
        required maxLength={100} autoComplete="off" />
    </>}
    {needsBusiness && <>
      <label htmlFor="onboarding-business-name">Business workspace name</label>
      <input id="onboarding-business-name" value={businessName} onChange={(event) => setBusinessName(event.target.value)}
        required maxLength={100} autoComplete="off" />
    </>}
    <p className="small-note">Use synthetic names. No bank login, SSN, EIN or tax details are needed. Household membership never grants private account access.</p>
    {error && <p role="alert">{error}</p>}
    <button type="submit" disabled={busy || status !== "ready"}>{busy ? "Creating…" : "Create workspace"}</button>
  </form>;
}
