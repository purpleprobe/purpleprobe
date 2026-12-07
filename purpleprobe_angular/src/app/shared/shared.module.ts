import { CommonModule } from '@angular/common';
import { NgModule } from '@angular/core';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { AvatarComponent } from './avatar.component';
import { ChatPanelComponent } from './chat-panel.component';
import { DiscoverListComponent } from './discover-list.component';
import { EmptyStateComponent } from './empty-state.component';
import { IconComponent } from './icon.component';
import { InlineSelectComponent } from './inline-select.component';
import { LogoComponent } from './logo.component';
import { ModalComponent } from './modal.component';
import { OverlaysComponent } from './overlays.component';
import { SeverityBadgeComponent } from './severity-badge.component';
import { StatCardComponent } from './stat-card.component';
import { StatusPillComponent } from './status-pill.component';
import { TimeAgoPipe } from './time.pipes';

const DECLARATIONS = [
  IconComponent, AvatarComponent, LogoComponent, ModalComponent, OverlaysComponent, InlineSelectComponent,
  EmptyStateComponent, SeverityBadgeComponent, StatusPillComponent, StatCardComponent, ChatPanelComponent, DiscoverListComponent,
  TimeAgoPipe
];

@NgModule({
  declarations: DECLARATIONS,
  imports: [CommonModule, FormsModule, ReactiveFormsModule, RouterModule],
  exports: [...DECLARATIONS, CommonModule, FormsModule, ReactiveFormsModule, RouterModule]
})
export class SharedModule {}
