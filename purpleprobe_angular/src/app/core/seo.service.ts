import { Injectable } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';

export const DEFAULT_TITLE = 'PurpleProbe - Autonomous pentest mission control';
const DEFAULT_DESCRIPTION = 'PurpleProbe is mission control for an autonomous pentesting agent: missions, live exposures, wire traffic, attack surface and tripwires in one signal room.';
const APP_SHORT_NAME = 'PurpleProbe';

/** Sets the document title (and a short description) per route. There's no public/SSR surface yet, so this
 *  stays simple; it can grow og:/twitter: tags the day a public report-sharing page exists. */
@Injectable({ providedIn: 'root' })
export class SeoService {
  constructor(private titleService: Title, private metaService: Meta) {}

  setTitle(title: string, description = DEFAULT_DESCRIPTION): void {
    this.titleService.setTitle(title ? `${title} | ${APP_SHORT_NAME}` : DEFAULT_TITLE);
    this.metaService.updateTag({ name: 'description', content: description });
  }

  reset(): void {
    this.titleService.setTitle(DEFAULT_TITLE);
    this.metaService.updateTag({ name: 'description', content: DEFAULT_DESCRIPTION });
  }
}

