import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { McpServer, McpTool } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-mcp-page',
  standalone: false,
  templateUrl: './mcp.component.html',
  styleUrl: './mcp.component.scss'
})
export class McpComponent implements OnInit {
  servers: McpServer[] = [];
  showForm = false;
  creating = false;
  connectingId: string | null = null;
  toolsForId: string | null = null;
  tools: McpTool[] = [];

  form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    transport: ['stdio' as 'stdio' | 'http', Validators.required],
    command: [''],
    argsText: [''],
    url: ['']
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Connectors');
    this.refresh();
  }

  refresh(): void {
    this.data.mcpServers().subscribe(rows => (this.servers = rows));
  }

  openForm(): void {
    this.form.reset({ name: '', transport: 'stdio', command: '', argsText: '', url: '' });
    this.showForm = true;
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    const raw = this.form.getRawValue();
    this.creating = true;
    this.data
      .registerMcpServer({
        name: raw.name,
        transport: raw.transport,
        command: raw.command || undefined,
        args: raw.argsText ? raw.argsText.split(' ').filter(Boolean) : [],
        url: raw.url || undefined
      })
      .subscribe({
        next: () => {
          this.creating = false;
          this.showForm = false;
          this.toast.success('Server registered - click Connect to discover its tools.');
          this.refresh();
        },
        error: () => {
          this.creating = false;
          this.toast.error("Couldn't register the server. Please check the fields and try again.");
        }
      });
  }

  connect(id: string): void {
    this.connectingId = id;
    this.data.connectMcpServer(id).subscribe({
      next: server => {
        this.connectingId = null;
        this.servers = this.servers.map(s => (s.id === server.id ? server : s));
        if (server.connected) {
          this.toast.success(`Connected - discovered ${server.toolCount} tool${server.toolCount === 1 ? '' : 's'}.`);
        } else {
          this.toast.error(server.lastError || 'Connection failed.');
        }
      },
      error: () => {
        this.connectingId = null;
        this.toast.error("Couldn't reach that server.");
      }
    });
  }

  viewTools(id: string): void {
    this.toolsForId = id;
    this.tools = [];
    this.data.mcpTools(id).subscribe(rows => (this.tools = rows));
  }

  remove(id: string): void {
    this.data.deleteMcpServer(id).subscribe(() => {
      this.servers = this.servers.filter(s => s.id !== id);
      this.toast.success('Server removed.');
    });
  }
}
