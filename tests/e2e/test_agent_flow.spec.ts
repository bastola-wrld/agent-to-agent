import { test, expect } from '@playwright/test';

test.describe('Full stack agent flow', () => {
  test('should route a logistics problem to the correct agent list', async ({ request }) => {
    const response = await request.post('/solve', {
      data: { problem: 'My package is delayed and I need an update for order 1' },
    });

    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.result).toBeTruthy();
    expect(Array.isArray(body.agents_used)).toBe(true);
    expect(body.agents_used.length).toBeGreaterThanOrEqual(1);
  });

  test('should return a summary and agent results for a payment failure scenario', async ({ request }) => {
    const response = await request.post('/solve', {
      data: { problem: 'Payment failed for order 1 and the customer needs a refund' },
    });

    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.agents_used).toContain('payment_agent');
  });

  test('should return a result for inventory questions', async ({ request }) => {
    const response = await request.post('/solve', {
      data: { problem: 'Is product ABC123 out of stock?' },
    });

    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.result).toBeDefined();
  });

  test('should handle customer service escalation questions', async ({ request }) => {
    const response = await request.post('/solve', {
      data: { problem: 'A customer complaint says the order never arrived' },
    });

    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.agents_used).toContain('customer_service_agent');
  });

  test('should produce a final summary for a mixed e-commerce problem', async ({ request }) => {
    const response = await request.post('/solve', {
      data: { problem: 'Order 1 is delayed and payment is pending' },
    });

    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.result).toBeTruthy();
    expect(body.agents_used.length).toBeGreaterThanOrEqual(1);
  });
});
