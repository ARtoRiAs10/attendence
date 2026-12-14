import { describe, it, expect } from 'vitest';
import { cn } from '../src/lib/utils';
import { sendEmail } from '../src/utils/mail.utils';

describe('cn (TDD)', () => {
  it('merges classes and resolves tailwind conflicts', () => {
    expect(cn('px-2', 'px-4')).toBe('px-4');
    expect(cn('text-red-500', false && 'hidden', 'font-bold')).toContain('font-bold');
  });
});

describe('mail.utils validation (TDD/BDD)', () => {
  it('Given an empty subject, When sending, Then it throws before any SMTP call', async () => {
    await expect(sendEmail({ sender: 'a@x.dev', receipients: 'b@y.dev', subject: ' ', message: 'hi' } as never))
      .rejects.toThrow(/required/);
  });
  it('Given no recipients, When sending, Then it throws', async () => {
    await expect(sendEmail({ sender: 'a@x.dev', receipients: '' as never, subject: 's', message: 'm' } as never))
      .rejects.toThrow(/required/);
  });
});
