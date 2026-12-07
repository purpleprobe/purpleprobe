import { Component } from '@angular/core';

/** Split layout used by every auth page: brand panel on the left, the form (projected) on the right. */
@Component({
  selector: 'pp-auth-shell',
  standalone: false,
  template: `
    <div class="auth">
      <section class="brand" aria-hidden="false">
        <div class="logo-pill"><pp-logo [iconSize]="30" [fontSize]="19" [light]="true" /></div>
        <div class="pitch">
          <span class="eyebrow"><i></i> Autonomous pentest &middot; Mission Control</span>
          <h1>Send the probe.<br />Keep the<br />controls.</h1>
          <p>PurpleProbe runs the operatives, trips a wire on every risky command, and hands you exposures the moment they're proven - not after the engagement ends.</p>
          <ul>
            <li><span><pp-icon name="radar" /></span><div><strong>Live mission radar</strong><small>Watch goals turn into intents, then into proven exposures.</small></div></li>
            <li><span><pp-icon name="shield" /></span><div><strong>Tripwires by default</strong><small>Destructive commands wait for your Go / No-Go before they run.</small></div></li>
            <li><span><pp-icon name="bug" /></span><div><strong>Exposures as they land</strong><small>Severity-scored, deduplicated, ready to export.</small></div></li>
          </ul>
        </div>
        <div class="float-card">
          <div class="fc-logo"><pp-icon name="circle-check" [stroke]="3" /></div>
          <div><strong>Exposure confirmed</strong><small>Default credentials \u00b7 High</small></div>
        </div>
        <span class="orb o1"></span><span class="orb o2"></span>
      </section>
      <section class="form-side">
        <div class="mobile-logo"><pp-logo [iconSize]="30" [fontSize]="19" /></div>
        <div class="form-card"><ng-content /></div>
        <p class="legal">Your organization's data stays isolated from every other PurpleProbe tenant - see how in the backend README.</p>
      </section>
    </div>
  `,
  styles: [`
    .auth { min-height: 100vh; display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); background: var(--pp-surface); }
    .brand { position: relative; overflow: hidden; color: #fff; padding: 2.5rem 3.5rem; display: flex; flex-direction: column; justify-content: space-between; gap: 2rem;
      background:
        radial-gradient(640px 360px at 100% 0%, rgba(124, 77, 255, 0.6), transparent 70%),
        radial-gradient(520px 320px at 0% 100%, rgba(200, 245, 66, 0.12), transparent 70%),
        linear-gradient(160deg, #1b1240 0%, #0c0919 75%); }
    .brand::before { content: ''; position: absolute; inset: 0; background-image: radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1px); background-size: 20px 20px; mask-image: linear-gradient(180deg, transparent, #000 60%); pointer-events: none; }
    .logo-pill { align-self: flex-start; position: relative; z-index: 2; }
    .pitch { position: relative; z-index: 2; max-width: 520px; }
    .eyebrow { display: inline-flex; align-items: center; gap: 0.5rem; font-family: var(--pp-font-mono); font-size: 0.68rem; font-weight: 600; letter-spacing: 0.16em; text-transform: uppercase; color: var(--pp-signal); margin-bottom: 1rem;
      i { width: 7px; height: 7px; border-radius: 50%; background: var(--pp-signal); box-shadow: 0 0 10px var(--pp-signal-glow); } }
    h1 { color: #fff; font-size: clamp(2.2rem, 4vw, 3.4rem); font-weight: 700; letter-spacing: -0.04em; line-height: 1.05; }
    .pitch > p { margin-top: 1.1rem; color: rgba(255, 255, 255, 0.78); font-size: 1rem; line-height: 1.7; }
    ul { margin-top: 2rem; display: grid; gap: 1rem; }
    li { display: flex; gap: 0.9rem; align-items: flex-start;
      span { width: 40px; height: 40px; border-radius: 12px; background: rgba(200, 245, 66, 0.1); border: 1px solid rgba(200, 245, 66, 0.3); color: var(--pp-signal); display: grid; place-items: center; font-size: 1.2rem; flex: none; }
      strong { display: block; font-family: var(--pp-font-display); font-weight: 600; } small { color: rgba(255, 255, 255, 0.7); font-size: 0.84rem; } }
    .float-card { position: relative; z-index: 2; align-self: flex-start; display: flex; align-items: center; gap: 0.8rem; background: var(--pp-surface); color: var(--pp-ink); border-radius: 14px; padding: 0.8rem 1.1rem; box-shadow: 0 18px 40px rgba(0, 0, 0, 0.4);
      .fc-logo { width: 36px; height: 36px; border-radius: 50%; background: var(--pp-green); color: #fff; display: grid; place-items: center; }
      strong { display: block; font-size: 0.88rem; } small { color: var(--pp-g600); } }
    .orb { position: absolute; border-radius: 50%; border: 1px solid rgba(200, 245, 66, 0.18); z-index: 1; }
    .o1 { width: 420px; height: 420px; right: -140px; top: -120px; box-shadow: inset 0 0 0 60px rgba(200, 245, 66, 0.02), 0 0 0 60px rgba(200, 245, 66, 0.03); }
    .o2 { width: 320px; height: 320px; right: 6%; bottom: -160px; border-color: rgba(255, 255, 255, 0.1); }
    .form-side { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 2rem 1.5rem; background: var(--pp-bg); }
    .form-card { width: min(420px, 100%); background: var(--pp-surface); border: 1px solid var(--pp-border); border-radius: var(--pp-r-lg); padding: 2rem 1.8rem; box-shadow: var(--pp-shadow-md); }
    .mobile-logo { display: none; margin-bottom: 1.5rem; }
    .legal { width: min(420px, 100%); margin-top: 1.1rem; text-align: center; font-size: 0.78rem; line-height: 1.5; color: var(--pp-g400); }
    @media (max-width: 900px) {
      .auth { grid-template-columns: 1fr; }
      .brand { display: none; }
      .mobile-logo { display: block; }
      .form-side { justify-content: flex-start; padding-top: 2.5rem; min-height: 100vh; }
    }
  `]
})
export class AuthShellComponent {}
