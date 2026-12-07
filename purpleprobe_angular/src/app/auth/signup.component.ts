import { Component } from '@angular/core';
import { FormBuilder, ValidationErrors, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../core/auth.service';
import { AuthFormBase } from './auth-form.base';

function matchPassword(group: { value: { password: string; confirm: string } }): ValidationErrors | null {
  return group.value.password === group.value.confirm ? null : { mismatch: true };
}

/** Creates a new Organization (the business signing up) plus its first user, who becomes its owner. */
@Component({
  selector: 'pp-signup',
  standalone: false,
  template: `
    <pp-auth-shell>
      <h2>Set up your mission control</h2>
      <p class="sub">Create your organization's account. Teammates can be invited once you're in.</p>

      @if (message) { <div class="pp-alert error"><pp-icon name="alert" /> {{ message }}</div> }

      <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <div class="field">
          <label class="pp-label" for="orgName">Organization name</label>
          <input id="orgName" class="pp-input" type="text" formControlName="orgName" autocomplete="organization" placeholder="e.g. Nimbus Retail" [class.invalid]="invalid('orgName')" />
          @if (invalid('orgName')) { <p class="pp-field-error">Give your organization a name.</p> }
        </div>
        <div class="field">
          <label class="pp-label" for="name">Your name</label>
          <input id="name" class="pp-input" type="text" formControlName="name" autocomplete="name" placeholder="Your name" [class.invalid]="invalid('name')" />
          @if (invalid('name')) { <p class="pp-field-error">Tell us what to call you.</p> }
        </div>
        <div class="field">
          <label class="pp-label" for="email">Email</label>
          <input id="email" class="pp-input" type="email" formControlName="email" autocomplete="email" placeholder="you@yourcompany.com" [class.invalid]="invalid('email')" />
          @if (invalid('email')) { <p class="pp-field-error">Enter a valid email address.</p> }
        </div>
        <div class="field">
          <label class="pp-label" for="password">Password</label>
          <input id="password" class="pp-input" type="password" formControlName="password" autocomplete="new-password" placeholder="At least 8 characters" [class.invalid]="invalid('password')" />
          @if (invalid('password')) { <p class="pp-field-error">Use at least 8 characters.</p> }
        </div>
        <div class="field">
          <label class="pp-label" for="confirm">Confirm password</label>
          <input id="confirm" class="pp-input" type="password" formControlName="confirm" autocomplete="new-password" placeholder="Type it again" [class.invalid]="form.errors?.['mismatch'] && form.controls.confirm.touched" />
          @if (form.errors?.['mismatch'] && form.controls.confirm.touched) { <p class="pp-field-error">Passwords don't match.</p> }
        </div>
        <button type="submit" class="pp-btn pp-btn-primary pp-btn-lg pp-btn-block" [disabled]="loading">
          @if (loading) { <span class="pp-spinner"></span> } Create account & continue
        </button>
      </form>
      <p class="switch">Already have an account? <a routerLink="/auth/login" class="pp-link">Log in</a></p>
    </pp-auth-shell>
  `,
  styles: [`
    h2 { font-size: 1.4rem; } .sub { color: var(--pp-g600); margin: 0.35rem 0 1.3rem; font-size: 0.9rem; }
    .field { margin-bottom: 1rem; }
    .pp-alert { margin-bottom: 1rem; }
    .switch { text-align: center; margin-top: 1.3rem; color: var(--pp-g600); font-size: 0.88rem; }
  `]
})
export class SignupComponent extends AuthFormBase {
  form = this.fb.nonNullable.group(
    {
      orgName: ['', Validators.required],
      name: ['', Validators.required],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirm: ['', Validators.required]
    },
    { validators: matchPassword }
  );

  constructor(private fb: FormBuilder, private auth: AuthService, private router: Router) {
    super();
  }

  invalid(name: 'orgName' | 'name' | 'email' | 'password'): boolean {
    const c = this.form.controls[name];
    return c.invalid && (c.touched || c.dirty);
  }

  submit(): void {
    this.form.markAllAsTouched();
    this.resetErrors();
    if (this.form.invalid) return;
    this.loading = true;
    const { orgName, name, email, password } = this.form.getRawValue();
    this.auth.signup({ orgName, name, email, password }).subscribe({
      next: () => this.router.navigateByUrl('/dashboard'),
      error: err => this.handleError(err)
    });
  }
}
