import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Amount, Button, ErrorState, Input, Sheet, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { useRefreshAll } from '@/lib/queries';
import { useRun } from '@/lib/use-run';
import { dateLabel, humanize } from '@/lib/labels';
import type { Page, Plan } from '@/lib/types';

type Contribution = { id: string; amount: string; contributed_on: string; evidence: string; voided: boolean };

export function GoalDetails({ plan }: { plan: Plan }) {
  const [panel, setPanel] = useState<'edit' | 'history' | null>(null);
  const [offset, setOffset] = useState(0);
  const { run, busy } = useRun();
  const refresh = useRefreshAll();
  const path = `/savings/plans/${plan.id}`;
  const history = useQuery({
    queryKey: ['contributions', plan.id, offset],
    queryFn: () => api<Page<Contribution>>(`${path}/contributions?limit=10&offset=${offset}`),
    enabled: panel === 'history',
  });
  return <div className="mt-3 flex flex-wrap gap-2">
    {['ACTIVE', 'PAUSED'].includes(plan.status) && <Button variant="alt" onClick={() => setPanel('edit')}>Edit goal</Button>}
    <Button variant="alt" onClick={() => { setOffset(0); setPanel('history'); }}>Contribution history</Button>
    <Sheet open={!!panel} onClose={() => setPanel(null)} title={panel === 'edit' ? 'Edit goal' : plan.name}>
      {panel === 'edit' ? <form className="grid gap-3" onSubmit={async e => {
        e.preventDefault();
        const body = Object.fromEntries(new FormData(e.currentTarget));
        if (await run(() => api(path, {method: 'PATCH', body}), 'Goal updated')) {
          setPanel(null);
          void refresh('plans', 'activity');
        }
      }}>
        <Input label="Goal name" name="name" required defaultValue={plan.name} />
        <Input label="Target (NGN)" type="number" step="0.01" min="0.01" required name="target_amount" defaultValue={plan.target_amount} />
        <Input label="Target date" type="date" name="target_date" required defaultValue={plan.target_date} />
        <Button type="submit" loading={busy}>Save goal</Button>
      </form> : <div className="grid gap-3 text-sm">
        <p>Self-reported contributions do not confirm a bank transfer.</p>
        {history.isPending ? <Skeleton className="h-20" /> : history.isError ? <ErrorState message={history.error.message} onRetry={() => void history.refetch()} /> : <>
          {!history.data.total && <p>No contributions recorded yet.</p>}
          {history.data.items.map(c => <div key={c.id} className="flex flex-wrap justify-between gap-2 border-b pb-2">
            <span>{dateLabel(c.contributed_on)} · {humanize(c.evidence)} {c.voided && '(voided)'}</span><Amount value={c.amount} size="sm" />
          </div>)}
          {offset > 0 && <Button variant="alt" onClick={() => setOffset(offset - 10)}>Previous</Button>}
          {offset + 10 < history.data.total && <Button variant="alt" onClick={() => setOffset(offset + 10)}>Next</Button>}
        </>}
      </div>}
    </Sheet>
  </div>;
}
