import { Component, Input, OnChanges, OnInit } from '@angular/core';
import { formatTokens } from '../core/constants';
import { DataService } from '../core/data.service';
import { ChatConversation, ChatMessage } from '../core/models';

/** Conversation list + thread, shared by the standalone /chat page and a task's "Chat" tab. With no `taskId`
 *  it shows every conversation; scoped to one task, it shows only that task's agent threads. */
@Component({
  selector: 'pp-chat-panel',
  standalone: false,
  templateUrl: './chat-panel.component.html',
  styleUrl: './chat-panel.component.scss'
})
export class ChatPanelComponent implements OnInit, OnChanges {
  @Input() taskId?: string;

  conversations: ChatConversation[] = [];
  activeId: string | null = null;
  messages: ChatMessage[] = [];
  draft = '';
  sending = false;

  private initialised = false;

  constructor(private data: DataService) {}

  ngOnInit(): void {
    // Plain `<pp-chat-panel />` with no `[taskId]` binding never fires ngOnChanges (Angular only calls it when
    // at least one @Input is bound in the template), so ngOnInit is the one guaranteed load for that case.
    this.initialised = true;
    this.load();
  }

  ngOnChanges(): void {
    if (this.initialised) this.load();
  }

  private load(): void {
    this.data.conversations(this.taskId).subscribe(rows => {
      this.conversations = [...rows].sort((a, b) => +new Date(b.lastTime) - +new Date(a.lastTime));
      if (!this.activeId && this.conversations.length) this.select(this.conversations[0]);
    });
  }

  get mainConversations(): ChatConversation[] {
    return this.conversations.filter(c => c.group === 'main');
  }

  get plannerConversations(): ChatConversation[] {
    return this.conversations.filter(c => c.group === 'planner');
  }

  get workerConversations(): ChatConversation[] {
    return this.conversations.filter(c => c.group === 'worker');
  }

  get active(): ChatConversation | undefined {
    return this.conversations.find(c => c.id === this.activeId);
  }

  select(conversation: ChatConversation): void {
    this.activeId = conversation.id;
    this.data.messages(conversation.id).subscribe(rows => (this.messages = rows));
  }

  send(): void {
    const text = this.draft.trim();
    if (!text || !this.activeId || this.sending) return;
    this.sending = true;
    const id = this.activeId;
    this.data.sendMessage(id, text).subscribe(rows => {
      this.messages = rows;
      this.draft = '';
      this.sending = false;
      // The mock agent reply lands a moment later (see DataService.sendMessage) - re-read once it should be in.
      setTimeout(() => {
        if (this.activeId === id) this.data.messages(id).subscribe(latest => (this.messages = latest));
      }, 800);
    });
  }

  fmtTokens(n: number): string {
    return formatTokens(n);
  }
}
