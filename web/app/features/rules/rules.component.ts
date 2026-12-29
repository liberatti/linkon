import { Component, OnInit, computed, effect, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatTableModule } from '@angular/material/table';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { AccessRule } from 'app/models/rule';
import { Peer } from 'app/models/peer';
import { RuleService } from 'app/services/rule.service';
import { PeerService } from 'app/services/peer.service';
import { SpaceService } from 'app/services/space.service';
import { AuthService } from 'app/services/auth.service';
import { NotificationService } from 'app/services/notification.service';
import { ConfirmDialogComponent } from 'app/shared/components/confirm-dialog/confirm-dialog.component';
import { RuleFormDialogComponent } from 'app/features/rules/dialogs/rule-form-dialog/rule-form-dialog.component';

@Component({
  selector: 'app-rules',
  standalone: true,
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTooltipModule,
    MatTableModule,
    MatSlideToggleModule,
    MatProgressSpinnerModule,
    MatDialogModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './rules.component.html',
  styleUrls: ['./rules.component.css']
})
export class RulesComponent implements OnInit {
  private ruleService = inject(RuleService);
  private peerService = inject(PeerService);
  private spaceService = inject(SpaceService);
  private authService = inject(AuthService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);
  private dialog = inject(MatDialog);

  readonly rules = signal<AccessRule[]>([]);
  readonly peers = signal<Peer[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly selectedSpace = this.spaceService.selectedSpace;

  readonly isSpaceOwner = computed(() => {
    if (this.authService.hasAnyAuthority(['admin', 'superuser'])) {
      return true;
    }
    const space = this.selectedSpace();
    const userId = this.authService.currentUser?.id;
    return Boolean(space?.owner_id && userId && String(space.owner_id) === String(userId));
  });

  readonly displayedColumns: string[] = [
    'status',
    'rule_type',
    'src_peer',
    'dst_peer',
    'proto',
    'port',
    'actions'
  ];

  readonly togglingRuleIds = signal<Set<string>>(new Set());

  private readonly peersById = computed(() => {
    const map = new Map<string, Peer>();
    this.peers().forEach((p) => map.set(p.id, p));
    return map;
  });

  constructor() {
    effect(() => {
      const space = this.selectedSpace();
      if (space?.id !== undefined) {
        this.loadData();
      }
    });
  }

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined) {
      this.isLoading.set(false);
      return;
    }

    this.isLoading.set(true);
    this.peerService.getBySpace(spaceId).subscribe({
      next: (res) => this.peers.set(res?.data || []),
      error: () => {}
    });

    this.ruleService.listBySpace(spaceId).subscribe({
      next: (list) => {
        this.rules.set(list || []);
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
      }
    });
  }

  getPeerLabel(peerId?: string | null): string {
    if (!peerId) return '-';
    const peer = this.peersById().get(peerId);
    return peer ? `${peer.name} (${peer.local_ip})` : peerId;
  }

  getTypeKey(rule: AccessRule): string {
    if (rule.rule_type === 'service') return 'RULES.MANAGEMENT.TYPES.SERVICE';
    if (rule.rule_type === 'host') return 'RULES.MANAGEMENT.TYPES.HOST';
    return 'RULES.MANAGEMENT.TYPES.ROUTING';
  }

  getSourceLabel(rule: AccessRule): string {
    if (rule.rule_type === 'service') {
      const internet = this.translate.instant('RULES.MANAGEMENT.TABLE.INTERNET');
      return rule.listen_port ? `${internet}:${rule.listen_port}` : internet;
    }
    if (rule.rule_type === 'host' && !rule.src_peer_id) {
      return this.translate.instant('RULES.MANAGEMENT.FORM.ALL_PEERS_IN_SPACE');
    }
    return this.getPeerLabel(rule.src_peer_id);
  }

  getDestinationLabel(rule: AccessRule): string {
    if (rule.rule_type === 'host') {
      return rule.target_host ? `${rule.target_host}:${rule.port}` : '-';
    }
    return this.getPeerLabel(rule.dst_peer_id);
  }

  getPortLabel(rule: AccessRule): string {
    if (
      (rule.rule_type === 'service' || rule.rule_type === 'host') &&
      rule.listen_port &&
      rule.listen_port !== rule.port
    ) {
      return `${rule.listen_port} → ${rule.port}`;
    }
    return String(rule.port);
  }

  openCreateDialog(): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined || !this.isSpaceOwner()) return;

    const dialogRef = this.dialog.open(RuleFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: { spaceId, peers: this.peers() }
    });

    dialogRef.afterClosed().subscribe((created: AccessRule | undefined) => {
      if (created) this.loadData();
    });
  }

  openEditDialog(rule: AccessRule): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined || !this.isSpaceOwner()) return;

    const dialogRef = this.dialog.open(RuleFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: { spaceId, peers: this.peers(), rule }
    });

    dialogRef.afterClosed().subscribe((updated: AccessRule | undefined) => {
      if (updated) this.loadData();
    });
  }

  toggleRule(rule: AccessRule, enabled: boolean): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined || !this.isSpaceOwner()) return;
    if (this.togglingRuleIds().has(rule.id)) return;

    this.togglingRuleIds.update((set) => {
      const next = new Set(set);
      next.add(rule.id);
      return next;
    });

    this.ruleService.toggleRuleStatus(spaceId, rule.id, enabled).subscribe({
      next: (updated) => {
        this.rules.update((list) =>
          list.map((item) => (item.id === rule.id ? { ...item, is_active: updated.is_active } : item))
        );
        this.togglingRuleIds.update((set) => {
          const next = new Set(set);
          next.delete(rule.id);
          return next;
        });
        this.notificationService.success(
          this.translate.instant(
            enabled
              ? 'RULES.MANAGEMENT.NOTIFICATIONS.ENABLED'
              : 'RULES.MANAGEMENT.NOTIFICATIONS.DISABLED'
          )
        );
      },
      error: () => {
        this.togglingRuleIds.update((set) => {
          const next = new Set(set);
          next.delete(rule.id);
          return next;
        });
        this.loadData();
      }
    });
  }

  deleteRule(rule: AccessRule): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined || !this.isSpaceOwner()) return;

    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      width: '400px',
      data: {
        title: this.translate.instant('RULES.MANAGEMENT.DELETE.CONFIRM_TITLE'),
        message: this.translate.instant('RULES.MANAGEMENT.DELETE.CONFIRM_MESSAGE', {
          port: rule.port,
          proto: rule.proto.toUpperCase()
        })
      }
    });

    dialogRef.afterClosed().subscribe((confirmed: boolean) => {
      if (!confirmed) return;
      this.ruleService.deleteRule(spaceId, rule.id).subscribe({
        next: () => {
          this.notificationService.success(
            this.translate.instant('RULES.MANAGEMENT.DELETE.SUCCESS')
          );
          this.loadData();
        },
        error: () => {}
      });
    });
  }
}
