import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Button, Card, ErrorState, SectionHeading, Select, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { useMe } from '@/lib/queries';
import { useRun } from '@/lib/use-run';

// The adapter passes through Novac data. Do not infer availability from HTTP 201.
type Bank = { bankCode: string; bankName: string };
type Details = { accountNumber: string | null; accountName: string | null; bankName: string | null; status: string; updatedAt: string };
function isBank(value: unknown): value is Bank {
  const bank = value as Partial<Bank> | null;
  return typeof bank?.bankCode === 'string' && !!bank.bankCode && typeof bank.bankName === 'string' && !!bank.bankName;
}
export function Receiving() {
  const { data: me } = useMe();
  const { run, busy } = useRun();
  const [requested, setRequested] = useState(false);
  const reservation = useQuery({
    queryKey: ['receiving-account'], retry: false,
    queryFn: () => api<{enabled: boolean; account: Details | null}>('/payments/receiving/account'),
  });
  const details = reservation.data?.account;
  const banks = useQuery({
    queryKey: ['receiving-banks'], retry: false, enabled: reservation.data?.enabled === true && !details,
    queryFn: async () => (await api<{items: unknown[]}>('/payments/receiving/banks')).items.filter(isBank),
  });
  if (reservation.isPending) return <Skeleton className="h-20" />;
  if (reservation.isError) return <ErrorState message="Could not check receiving status." onRetry={() => void reservation.refetch()} />;
  if (!reservation.data.enabled) return <Card>Receiving accounts are not enabled. Your external bank connections are separate.</Card>;
  return <Card>
    <SectionHeading title="Receiving account" description="A reserved account provided by Novac, not a KobIQ wallet. Only request one if you do not already have one." />
    {details ? <div className="grid gap-2" role="status">
      <p>Last recorded status: {details.status.replaceAll('_', ' ')} · {new Date(details.updatedAt).toLocaleDateString('en-NG')}</p>
      {details.bankName && <p>{details.bankName} · {details.accountName}</p>}
      {details.status.toUpperCase() === 'ACTIVE' ? <p>For an NGN transfer, confirm the recipient name in your banking app before sending to <strong>{details.accountNumber}</strong>.</p> : <p>Do not send money. Contact support if activation is unresolved.</p>}
      <p className="text-sm">These are the details at creation. Live status and incoming transfer history are not available here.</p>
    </div> : requested ? <p role="status">{busy ? 'Requesting account…' : 'Account not confirmed. Contact support before submitting another request.'}</p>
      : banks.isPending ? <Skeleton className="h-16" /> : banks.isError ? <ErrorState message="Receiving banks unavailable." onRetry={() => void banks.refetch()} />
      : !banks.data.length ? <p>No supported receiving banks available.</p> : <form className="grid gap-3" onSubmit={e => {
        e.preventDefault();
        if (!me || requested) return;
        const bank_code = new FormData(e.currentTarget).get('bank');
        setRequested(true);
        void run(async () => {
          const {first_name, last_name, email} = me;
          await api<Details>('/payments/receiving/accounts', {method:'POST', body: {
            first_name, last_name, email, bank_code, account_type: 'reserved', account_name: `${first_name} ${last_name}`,
          }});
        }).finally(() => void reservation.refetch());
      }}>
        <Select required label="Receiving bank" name="bank"><option value="">Select a bank</option>
          {banks.data.map(b => <option key={b.bankCode} value={b.bankCode}>{b.bankName}</option>)}
        </Select>
        <label><input required type="checkbox" /> Share my profile name and email with Novac to request a reserved account.</label>
        <Button type="submit" disabled={!me}>Request account</Button>
      </form>}
  </Card>;
}
