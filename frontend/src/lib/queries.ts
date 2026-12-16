"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type {
  Activity, Balance, BankConnection, BankTx, FinanceRecord, Forecast, GuardianAssessment, Me, SimulationItem, SnapshotItem, Opportunity, Page, Payment, Plan, Preferences, Summary, Twin, Upcoming,
} from "./types";

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/users/me"), retry: false });
export const usePlans = () => useQuery({ queryKey: ["plans"], queryFn: () => api<Page<Plan>>("/savings/plans") });
export function useOpportunities(q: string, category = '', free = false, closed = false, offset = 0) {
  const params = new URLSearchParams({ q, free_only: String(free), include_closed: String(closed), offset: String(offset), limit: '20' });
  if (category) params.set('category', category);
  return useQuery({ queryKey: ['opportunities', params.toString()], queryFn: () => api<Page<Opportunity>>(`/opportunities?${params}`) });
}
export function useActivity(q = '', source = '', offset = 0) {
  const params = new URLSearchParams({ q, source, offset: String(offset), limit: '25' });
  return useQuery({ queryKey: ['activity', q, source, offset], queryFn: () => api<Page<Activity>>(`/activity?${params}`) });
}
export const useRecords = () => useQuery({ queryKey: ["records"], queryFn: () => api<Page<FinanceRecord>>("/finance/records") });
export const useBalance = () => useQuery({ queryKey: ["balance"], queryFn: () => api<Balance>("/finance/balance") });
export const usePreferences = () => useQuery({ queryKey: ["preferences"], queryFn: () => api<Preferences>("/finance/preferences") });
export const useSummary = () => useQuery({ queryKey: ["summary"], queryFn: () => api<Summary>("/finance/summary") });
export const useUpcoming = () => useQuery({ queryKey: ["upcoming"], queryFn: () => api<Upcoming>("/finance/upcoming") });
export const useTwin = () => useQuery({ queryKey: ["twin"], queryFn: () => api<Twin>("/intelligence/twin") });
export const useBanks = () => useQuery({ queryKey: ["banks"], queryFn: () => api<BankConnection[]>("/bank-connections") });
export const useBankTx = (id: string) =>
  useQuery({ queryKey: ["bank-tx", id], queryFn: () => api<BankTx[]>(`/bank-connections/${id}/transactions`), enabled: !!id });
export const usePayments = () => useQuery({ queryKey: ["payments"], queryFn: () => api<Page<Payment>>("/payments") });

const FINANCE_KEYS = ["plans", "records", "balance", "preferences", "summary", "upcoming", "banks", "bank-tx", "activity", "twin", "payments"];
export function useRefreshAll() {
  const qc = useQueryClient();
  return (...keys: string[]) =>
    Promise.all([...new Set([
      ...(keys.length ? keys : FINANCE_KEYS),
      'activity', 'twin', 'twin-history', 'forecast', 'guardian-history',
      ...(keys.includes('plans') ? ['recommended', 'contributions'] : []),
    ])].map((k) => qc.invalidateQueries({ queryKey: [k] })));
}

/** Generic mutation used for simple POST/PATCH/DELETE calls; callers decide what to toast. */
export function useCall() {
  const refresh = useRefreshAll();
  return useMutation({
    mutationFn: (input: { path: string; method?: "POST" | "PATCH" | "PUT" | "DELETE"; body?: unknown; headers?: Record<string, string> }) =>
      api(input.path, { method: input.method ?? "POST", body: input.body, headers: input.headers }),
    onSuccess: () => void refresh(),
  });
}

export const useForecast = () => useQuery({ queryKey: ["forecast"], queryFn: () => api<Forecast>("/intelligence/twin/forecast?horizon_months=3"), retry: false });
export const useTwinHistory = () => useQuery({ queryKey: ["twin-history"], queryFn: () => api<Page<SnapshotItem>>("/intelligence/twin/history?limit=5") });
export const useGuardianHistory = () => useQuery({ queryKey: ["guardian-history"], queryFn: () => api<Page<GuardianAssessment>>("/intelligence/guardian/assessments?limit=10") });
export const useSimulationHistory = () => useQuery({ queryKey: ["simulation-history"], queryFn: () => api<Page<SimulationItem>>("/intelligence/simulations?limit=5") });
export const useRecommended = () => useQuery({
  queryKey: ['recommended'],
  queryFn: () => api<Page<{ opportunity: Opportunity; why_matched?: string[] }>>('/opportunities/recommendations'),
  select: page => ({ ...page, items: page.items.map(item => ({ ...item.opportunity, why_matched: item.why_matched })) }),
});
