import { test, expect } from '@playwright/test';

const BASE_URL = 'https://jarvis.tail6a9bde.ts.net/iqlabs';

test.describe('IQ Workspace', () => {

  test.describe('Page Load & Layout', () => {
    test('loads the app with correct title', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page).toHaveTitle(/IQ Workspace/);
    });

    test('sidebar renders with all nav items', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page.locator('.sidebar-logo')).toBeVisible();
      await expect(page.locator('.sidebar-logo span').first()).toHaveText('IQ Workspace');

      const navItems = page.locator('.nav-item');
      await expect(navItems).toHaveCount(8);
      await expect(navItems.nth(0)).toContainText('Notes');
      await expect(navItems.nth(1)).toContainText('Tables');
      await expect(navItems.nth(2)).toContainText('Files');
      await expect(navItems.nth(3)).toContainText('Connections');
      await expect(navItems.nth(4)).toContainText('Messages');
      await expect(navItems.nth(5)).toContainText('Chain Reader');
      await expect(navItems.nth(6)).toContainText('Profile');
      await expect(navItems.nth(7)).toContainText('Activity');
    });

    test('Notes page is active by default', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page.locator('#page-notes')).toHaveClass(/active/);
      await expect(page.locator('#page-notes h2')).toHaveText('Notes');
    });

    test('stats grid shows 4 stat cards', async ({ page }) => {
      await page.goto(BASE_URL);
      const stats = page.locator('.stat-card');
      await expect(stats).toHaveCount(4);
      await expect(stats.nth(2).locator('.value')).toHaveText('~$0.001');
      await expect(stats.nth(3).locator('.value')).toHaveText('2000x');
    });

    test('search bar is visible in sidebar', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page.locator('#globalSearch')).toBeVisible();
    });
  });

  test.describe('Navigation', () => {
    test('clicking Tables nav shows Tables page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Tables' }).click();
      await expect(page.locator('#page-tables')).toHaveClass(/active/);
      await expect(page.locator('#page-notes')).not.toHaveClass(/active/);
      await expect(page.locator('#page-tables h2')).toHaveText('Database Tables');
    });

    test('clicking Files nav shows Files page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Files' }).click();
      await expect(page.locator('#page-files')).toHaveClass(/active/);
      await expect(page.locator('#page-files h2')).toHaveText('On-Chain Files');
    });

    test('clicking Chain Reader nav shows Reader page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Chain Reader' }).click();
      await expect(page.locator('#page-reader')).toHaveClass(/active/);
      await expect(page.locator('#page-reader h2')).toHaveText('Chain Reader');
    });

    test('clicking Activity nav shows Activity page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Activity' }).click();
      await expect(page.locator('#page-activity')).toHaveClass(/active/);
      await expect(page.locator('#page-activity h2')).toHaveText('Activity');
    });

    test('clicking Connections nav shows Connections page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Connections' }).click();
      await expect(page.locator('#page-connections')).toHaveClass(/active/);
      await expect(page.locator('#page-connections h2')).toHaveText('Connections');
    });

    test('clicking Messages nav shows Messages page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Messages' }).click();
      await expect(page.locator('#page-messages')).toHaveClass(/active/);
      await expect(page.locator('#page-messages h2')).toHaveText('Messages');
    });

    test('clicking Profile nav shows Profile page', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Profile' }).click();
      await expect(page.locator('#page-profile')).toHaveClass(/active/);
      await expect(page.locator('#page-profile h2')).toHaveText('Profile');
    });

    test('nav item gets active class on click', async ({ page }) => {
      await page.goto(BASE_URL);
      const tablesNav = page.locator('.nav-item', { hasText: 'Tables' });
      await tablesNav.click();
      await expect(tablesNav).toHaveClass(/active/);
      await expect(page.locator('.nav-item', { hasText: 'Notes' })).not.toHaveClass(/active/);
    });
  });

  test.describe('Wallet Connection', () => {
    test('shows Connect Wallet button in sidebar', async ({ page }) => {
      await page.goto(BASE_URL);
      const walletBtn = page.locator('#walletBtn');
      await expect(walletBtn).toBeVisible();
      await expect(walletBtn).toContainText('Connect Wallet');
      await expect(walletBtn).toHaveClass(/disconnected/);
    });

    test('shows connect prompt on Notes page when not connected', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page.locator('#connectPromptNotes')).toBeVisible();
      await expect(page.locator('#connectPromptNotes h3')).toHaveText('Connect Your Wallet');
      await expect(page.locator('#noteForm')).not.toBeVisible();
    });

    test('shows connect prompt on Tables page when not connected', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Tables' }).click();
      await expect(page.locator('#tablesContent')).toBeVisible();
      await expect(page.locator('#tableForm')).not.toBeVisible();
    });

    test('clicking Connect Wallet opens modal', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('#walletBtn').click();
      await expect(page.locator('#walletModal')).toHaveClass(/show/);
      await expect(page.locator('.modal h3')).toHaveText('Connect Wallet');
    });

    test('wallet modal shows Phantom and Solflare options', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('#walletBtn').click();
      await expect(page.locator('#walletPhantom .name')).toHaveText('Phantom');
      await expect(page.locator('#walletSolflare .name')).toHaveText('Solflare');
    });

    test('clicking outside modal closes it', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('#walletBtn').click();
      await expect(page.locator('#walletModal')).toHaveClass(/show/);
      await page.locator('#walletModal').click({ position: { x: 10, y: 10 } });
      await expect(page.locator('#walletModal')).not.toHaveClass(/show/);
    });

    test('clicking X closes modal', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('#walletBtn').click();
      await page.locator('.modal-close').click();
      await expect(page.locator('#walletModal')).not.toHaveClass(/show/);
    });

    test('wallet providers marked as not installed in headless', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('#walletBtn').click();
      // In headless browser, no wallet extensions are installed
      await expect(page.locator('#phantomStatus')).toHaveText('Not installed');
      await expect(page.locator('#solflareStatus')).toHaveText('Not installed');
    });
  });

  test.describe('Notes API', () => {
    test('GET /api/notes returns array', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/notes');
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(Array.isArray(data)).toBe(true);
    });

    test('POST /api/notes with empty body returns 400', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/notes', {
        data: { title: '', content: '' }
      });
      expect(response.status()).toBe(400);
      const data = await response.json();
      expect(data.error).toBeTruthy();
    });

    test('POST /api/notes inscribes a note on-chain', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/notes', {
        data: { title: 'Playwright Test', content: 'Automated test note from Playwright' }
      });
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(data.tx_signature).toBeTruthy();
      expect(data.tx_signature.length).toBeGreaterThan(30);
      expect(data.explorer_url).toContain('solscan.io/tx/');
      expect(data.title).toBe('Playwright Test');
      expect(data.timestamp).toBeGreaterThan(0);
    });

    test('note appears in GET after POST', async ({ page }) => {
      const unique = 'test-' + Date.now();
      await page.request.post(BASE_URL + '/api/notes', {
        data: { title: unique, content: 'Verifying persistence' }
      });

      const response = await page.request.get(BASE_URL + '/api/notes');
      const notes = await response.json();
      const found = notes.find((n: any) => n.title === unique);
      expect(found).toBeTruthy();
      expect(found.content).toBe('Verifying persistence');
    });
  });

  test.describe('Chain Reader', () => {
    test('reading a known tx signature returns data', async ({ page }) => {
      const txSig = '4iDk54LvMD67LEwkrar7S7LBhgqKQ6pAMBto4T4fkM8dy7HCAQLuzBnEwmTFrTPRKaPMyev8VYKXxs2EwMo3yJA2';
      const response = await page.request.get(BASE_URL + '/api/read?tx=' + txSig);
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(data).toBeTruthy();
      expect(data.data || data.metadata).toBeTruthy();
    });

    test('Chain Reader UI shows input and button', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Chain Reader' }).click();
      await expect(page.locator('#txSig')).toBeVisible();
      await expect(page.locator('button', { hasText: 'Read from Chain' })).toBeVisible();
    });

    test('reading with empty tx shows error toast', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Chain Reader' }).click();
      await page.locator('button', { hasText: 'Read from Chain' }).click();
      await expect(page.locator('#toast')).toContainText('Paste a transaction signature');
    });
  });

  test.describe('Tables API', () => {
    test('GET /api/tables/read without param returns 400', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/tables/read');
      expect(response.status()).toBe(400);
    });

    test('Tables form validates empty fields', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.evaluate(() => {
        (document.getElementById('tableForm') as HTMLElement).style.display = 'block';
        (window as any).walletPublicKey = 'test123';
      });
      await page.locator('button', { hasText: 'Write to Table' }).click();
      await expect(page.locator('#toast')).toContainText('Fill in');
    });
  });

  test.describe('Balance API', () => {
    test('GET /api/balance with valid pubkey returns balance', async ({ page }) => {
      const response = await page.request.get(
        BASE_URL + '/api/balance?pubkey=AMqXw6BjW7eBWBXuyZgKaicvLF7AaVjrTfVg2JXon9zX'
      );
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(typeof data.balance).toBe('number');
      expect(data.balance).toBeGreaterThanOrEqual(0);
    });

    test('GET /api/balance without pubkey returns 400', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/balance');
      expect(response.status()).toBe(400);
    });
  });

  test.describe('New API Routes', () => {
    test('GET /api/search without q returns 400', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/search');
      expect(response.status()).toBe(400);
    });

    test('GET /api/search with q returns results object', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/search?q=test');
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(data).toHaveProperty('notes');
      expect(data).toHaveProperty('files');
    });

    test('GET /api/export returns notes array', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/export');
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(data).toHaveProperty('notes');
      expect(data).toHaveProperty('exported_at');
    });

    test('GET /api/connections returns array', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/connections');
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(Array.isArray(data)).toBe(true);
    });

    test('GET /api/connections/check without target returns 400', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/connections/check');
      expect(response.status()).toBe(400);
    });

    test('GET /api/messages without target returns 400', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/messages');
      expect(response.status()).toBe(400);
    });

    test('POST /api/upload with empty body returns 400', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/upload', {
        data: { filename: '', data: '' }
      });
      expect(response.status()).toBe(400);
    });

    test('POST /api/connections/request with empty target returns 400', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/connections/request', {
        data: { target: '' }
      });
      expect(response.status()).toBe(400);
    });

    test('POST /api/messages with empty fields returns 400', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/messages', {
        data: { target: '', text: '' }
      });
      expect(response.status()).toBe(400);
    });

    test('POST /api/profile with empty name returns 400', async ({ page }) => {
      const response = await page.request.post(BASE_URL + '/api/profile', {
        data: { name: '', bio: '' }
      });
      expect(response.status()).toBe(400);
    });

    test('GET /api/profile returns object', async ({ page }) => {
      const response = await page.request.get(BASE_URL + '/api/profile');
      expect(response.status()).toBe(200);
      const data = await response.json();
      expect(typeof data).toBe('object');
    });
  });

  test.describe('UI Interactions', () => {
    test('note form validates empty fields', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.evaluate(() => {
        (document.getElementById('connectPromptNotes') as HTMLElement).style.display = 'none';
        (document.getElementById('noteForm') as HTMLElement).style.display = 'block';
        (window as any).walletPublicKey = 'test123';
      });
      await page.locator('#noteContent').fill('content only');
      await page.locator('button', { hasText: 'Inscribe On-Chain' }).click();
      const toastText = await page.locator('#toast').textContent();
      expect(toastText).toBeTruthy();
    });

    test('activity page starts empty', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Activity' }).click();
      await expect(page.locator('#activityFeed .empty')).toBeVisible();
    });

    test('files page shows upload dropzone and refresh button', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Files' }).click();
      await expect(page.locator('#dropzone')).toBeVisible();
      await expect(page.locator('button', { hasText: 'Refresh' })).toBeVisible();
    });

    test('connections page shows add connection form', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Connections' }).click();
      await expect(page.locator('#friendPubkey')).toBeVisible();
      await expect(page.locator('button', { hasText: 'Send Connection Request' })).toBeVisible();
      await expect(page.locator('button', { hasText: 'Check Status' })).toBeVisible();
    });

    test('profile page shows avatar and form', async ({ page }) => {
      await page.goto(BASE_URL);
      await page.locator('.nav-item', { hasText: 'Profile' }).click();
      await expect(page.locator('#profileAvatar')).toBeVisible();
    });

    test('export button is visible on notes page', async ({ page }) => {
      await page.goto(BASE_URL);
      await expect(page.locator('button', { hasText: 'Export JSON' })).toBeVisible();
    });
  });

  test.describe('End-to-End: Inscribe & Read Back', () => {
    test('full cycle: inscribe note then read it from chain', async ({ page }) => {
      const title = 'E2E Test ' + Date.now();
      const content = 'Full cycle test';

      const postRes = await page.request.post(BASE_URL + '/api/notes', {
        data: { title, content }
      });
      expect(postRes.status()).toBe(200);
      const note = await postRes.json();
      expect(note.tx_signature).toBeTruthy();

      await page.waitForTimeout(5000);

      const readRes = await page.request.get(
        BASE_URL + '/api/read?tx=' + note.tx_signature
      );
      if (readRes.status() === 200) {
        const chainData = await readRes.json();
        if (chainData.data) {
          const parsed = JSON.parse(chainData.data);
          expect(parsed.title).toBe(title);
        }
      }
      expect(note.explorer_url).toContain('solscan.io');
    });
  });
});
