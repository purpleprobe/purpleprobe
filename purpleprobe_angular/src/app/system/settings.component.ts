import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { ActivatedRoute } from '@angular/router';
import { AuthService } from '../core/auth.service';
import { DataService } from '../core/data.service';
import { OrgAccount, Operator, Plan, Subscription } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ThemeService } from '../core/theme.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-settings-page',
  standalone: false,
  templateUrl: './settings.component.html',
  styleUrl: './settings.component.scss'
})
export class SettingsComponent implements OnInit {
  operator: Operator | null = null;
  organization: OrgAccount | null = null;
  plans: Plan[] = [];
  subscription: Subscription | null = null;
  checkingOut: string | null = null;

  constructor(
    public theme: ThemeService,
    private auth: AuthService,
    private data: DataService,
    private seo: SeoService,
    private toast: ToastService,
    private router: Router,
    private route: ActivatedRoute
  ) {}

  ngOnInit(): void {
    this.seo.setTitle('Control Panel');
    this.auth.operator$.subscribe(op => (this.operator = op));
    this.auth.org$.subscribe(org => (this.organization = org));
    this.data.plans().subscribe(rows => (this.plans = rows));
    this.data.subscription().subscribe(sub => (this.subscription = sub));

    const billingStatus = this.route.snapshot.queryParamMap.get('billing');
    if (billingStatus === 'success') this.toast.success('Subscription updated.');
    if (billingStatus === 'cancelled') this.toast.info('Checkout was cancelled.');
  }

  save(): void {
    this.toast.success('Settings saved.');
  }

  checkout(planKey: string): void {
    this.checkingOut = planKey;
    this.data.checkout(planKey).subscribe({
      next: res => (window.location.href = res.checkoutUrl),
      error: () => {
        this.checkingOut = null;
        this.toast.error("Billing isn't set up on this server yet - ask your admin to configure Stripe.");
      }
    });
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/auth/login']);
  }
}

