import { useState } from 'react';
import { Button, Input, Select, Sheet } from '@/components/ui';
import { api } from '@/lib/api';
import { categoryLabel } from '@/lib/labels';
import { useRun } from '@/lib/use-run';

export const categories = ['campus_deal','affordable_service','group_purchase','student_earning','scholarship_grant','student_business','verified_vendor'];

export function SubmitListing() {
  const [open, setOpen] = useState(false);
  const { run, busy } = useRun();
  return <div>
    <Button variant="alt" onClick={() => setOpen(true)}>Submit a listing</Button>
    <Sheet open={open} onClose={() => setOpen(false)} title="Submit for review">
      <form className="grid gap-3" onSubmit={async e => {
        e.preventDefault();
        const body = Object.fromEntries([...new FormData(e.currentTarget)].filter(([,v]) => v !== ''));
        if (await run(() => api('/opportunities', { method: 'POST', body }), 'Submitted for moderation. Not published yet.')) setOpen(false);
      }}>
        <Select label="Listing category" name="category">{categories.map(c => <option key={c} value={c}>{categoryLabel(c)}</option>)}</Select>
        <Input label="Title" required name="title" maxLength={150} />
        <Input label="Organiser" required name="organiser" />
        <Input label="Description" required name="description" maxLength={5000} />
        <Input label="Eligibility" required name="eligibility" maxLength={2000} />
        <Input label="How to take part" required name="participation_instructions" maxLength={2000} />
        <Input label="Closing date (optional)" name="closes_on" type="date" />
        <Input label="Fee in NGN (if applicable)" name="fee_amount" type="number" step="0.01" min="0.01" />
        <Button type="submit" loading={busy}>Send for moderation</Button>
      </form>
    </Sheet>
  </div>;
}
