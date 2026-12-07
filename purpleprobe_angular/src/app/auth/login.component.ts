import { Component } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../core/auth.service';
import { AuthFormBase } from './auth-form.base';

@Component({
  selector: 'pp-login',
  standalone: false,
  template: `
    <pp-auth-shell>
      <h2>Welcome back</h2>
      <p class="sub">Log in to open Mission Control.</p>

      @if (message) { <div class="pp-alert error"><pp-icon name="alert" /> {{ message }}</div> }

      <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <div class="field">
          <label class="pp-label" for="email">Email</label>
          <input id="email" class="pp-input" type="email" formControlName="email" autocomplete="email" placeholder="you@purpleprobe.io" [class.invalid]="invalid('email')" />
          @if (invalid('email')) { <p class="pp-field-error">Enter a valid email address.</p> }
        </div>
        <div class="field">
          <label class="pp-label" for="password">Password</label>
          <input id="password" class="pp-input" type="password" formControlName="password" autocomplete="current-password" placeholder="Your password" [class.invalid]="invalid('password')" />
          @if (invalid('password')) { <p class="pp-field-error">Enter your password.</p> }
        </div>
        <button type="submit" class="pp-btn pp-btn-primary pp-btn-lg pp-btn-block" [disabled]="loading">
          @if (loading) { <span class="pp-spinner"></span> } Log in
        </button>
      </form>
      <p class="switch">New to PurpleProbe? <a routerLink="/auth/signup" class="pp-link">Create an account</a></p>
    </pp-auth-shell>
  `,
  styles: [`
    h2 { font-size: 1.4rem; } .sub { color: var(--pp-g600); margin: 0.35rem 0 1.3rem; font-size: 0.9rem; }
    .field { margin-bottom: 1rem; }
    .pp-alert { margin-bottom: 1rem; }
    .switch { text-align: center; margin-top: 1.3rem; color: var(--pp-g600); font-size: 0.88rem; }
  `]
})
export class LoginComponent extends AuthFormBase {
  form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required]
  });

  constructor(private fb: FormBuilder, private auth: AuthService, private router: Router) {
    super();
  }

  invalid(name: 'email' | 'password'): boolean {
    const c = this.form.controls[name];
    return c.invalid && (c.touched || c.dirty);
  }

  submit(): void {
    this.form.markAllAsTouched();
    this.resetErrors();
    if (this.form.invalid) return;
    this.loading = true;
    const { email, password } = this.form.getRawValue();
    this.auth.login(email, password).subscribe({
      next: () => this.router.navigateByUrl('/dashboard'),
      error: err => this.handleError(err)
    });
  }
}
