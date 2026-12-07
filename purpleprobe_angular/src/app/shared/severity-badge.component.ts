import { Component, Input } from '@angular/core';
import { SEVERITY_LABEL } from '../core/constants';
import { Severity } from '../core/models';

/** Critical/High/Medium/Low pill - the colour carries the meaning everywhere (findings table, task cards, dashboard stats). */
@Component({
  selector: 'pp-severity',
  standalone: false,
  template: `<span class="pp-sev" [class]="'pp-sev-' + severity">{{ SEVERITY_LABEL[severity] }}</span>`
})
export class SeverityBadgeComponent {
  @Input() severity: Severity = 'low';
  readonly SEVERITY_LABEL = SEVERITY_LABEL;
}
