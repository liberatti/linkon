import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { Peer } from 'app/models/peer';
import { AccessRule, AccessRuleCreateRequest, RuleType } from 'app/models/rule';
import { RuleService } from 'app/services/rule.service';
import { NotificationService } from 'app/services/notification.service';

export interface RuleFormData {
  spaceId: number;
  peers: Peer[];
  rule?: AccessRule;
}

@Component({
  selector: 'app-rule-form-dialog',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatProgressSpinnerModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './rule-form-dialog.component.html',
  styleUrls: ['./rule-form-dialog.component.css']
})
export class RuleFormDialogComponent implements OnInit {
  private fb = inject(FormBuilder);
  private ruleService = inject(RuleService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isSubmitting = signal(false);
  readonly isEditMode = signal(false);

  readonly form = this.fb.nonNullable.group({
    rule_type: ['routing' as RuleType, [Validators.required]],
    src_peer_id: ['', [Validators.required]],
    dst_peer_id: ['', [Validators.required]],
    target_host: [''],
    proto: ['tcp' as 'tcp' | 'udp', [Validators.required]],
    listen_port: [8080, [Validators.min(1), Validators.max(65535)]],
    port: [8080, [Validators.required, Validators.min(1), Validators.max(65535)]]
  });

  constructor(
    public dialogRef: MatDialogRef<RuleFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: RuleFormData
  ) {
    this.form.controls.rule_type.valueChanges.subscribe((type) => {
      this.applyTypeValidators(type);
    });

    this.form.controls.src_peer_id.valueChanges.subscribe((srcId) => {
      if (this.isRoutingRule && srcId && srcId === this.form.controls.dst_peer_id.value) {
        this.form.controls.dst_peer_id.setValue('');
      }
    });

    this.form.controls.dst_peer_id.valueChanges.subscribe((dstId) => {
      if (this.isRoutingRule && dstId && dstId === this.form.controls.src_peer_id.value) {
        this.form.controls.src_peer_id.setValue('');
      }
    });
  }

  private applyTypeValidators(type: RuleType): void {
    if (type === 'service') {
      this.form.controls.src_peer_id.clearValidators();
      this.form.controls.src_peer_id.setValue('');
      this.form.controls.dst_peer_id.setValidators([Validators.required]);
      this.form.controls.target_host.clearValidators();
      this.form.controls.target_host.setValue('');
      this.form.controls.listen_port.setValidators([
        Validators.required,
        Validators.min(1),
        Validators.max(65535)
      ]);
    } else if (type === 'host') {
      this.form.controls.src_peer_id.clearValidators();
      this.form.controls.dst_peer_id.clearValidators();
      this.form.controls.dst_peer_id.setValue('');
      this.form.controls.target_host.setValidators([
        Validators.required,
        Validators.pattern(/^[a-zA-Z0-9._-]{1,255}$/)
      ]);
      this.form.controls.listen_port.setValidators([
        Validators.required,
        Validators.min(1),
        Validators.max(65535)
      ]);
    } else {
      this.form.controls.src_peer_id.setValidators([Validators.required]);
      this.form.controls.dst_peer_id.setValidators([Validators.required]);
      this.form.controls.target_host.clearValidators();
      this.form.controls.target_host.setValue('');
      this.form.controls.listen_port.setValidators([
        Validators.min(1),
        Validators.max(65535)
      ]);
    }
    this.form.controls.src_peer_id.updateValueAndValidity();
    this.form.controls.dst_peer_id.updateValueAndValidity();
    this.form.controls.target_host.updateValueAndValidity();
    this.form.controls.listen_port.updateValueAndValidity();
  }

  ngOnInit(): void {
    const rule = this.data?.rule;
    if (rule) {
      this.isEditMode.set(true);
      const ruleType = rule.rule_type || 'routing';
      this.applyTypeValidators(ruleType);
      this.form.patchValue({
        rule_type: ruleType,
        src_peer_id: rule.src_peer_id || '',
        dst_peer_id: rule.dst_peer_id || '',
        target_host: rule.target_host || '',
        proto: rule.proto || 'tcp',
        listen_port: rule.listen_port ?? rule.port,
        port: rule.port
      });
    }
  }

  get isRoutingRule(): boolean {
    return this.form.controls.rule_type.value === 'routing';
  }

  get isServiceRule(): boolean {
    return this.form.controls.rule_type.value === 'service';
  }

  get isHostRule(): boolean {
    return this.form.controls.rule_type.value === 'host';
  }

  get typeHintKey(): string {
    if (this.isServiceRule) return 'RULES.MANAGEMENT.FORM.TYPE_SERVICE_HINT';
    if (this.isHostRule) return 'RULES.MANAGEMENT.FORM.TYPE_HOST_HINT';
    return 'RULES.MANAGEMENT.FORM.TYPE_ROUTING_HINT';
  }

  get hasSamePeer(): boolean {
    if (!this.isRoutingRule) return false;
    const src = this.form.controls.src_peer_id.value;
    const dst = this.form.controls.dst_peer_id.value;
    return Boolean(src && dst && src === dst);
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  onSubmit(): void {
    if (this.form.invalid || this.isSubmitting()) {
      this.form.markAllAsTouched();
      return;
    }

    const raw = this.form.getRawValue();
    if (raw.rule_type === 'routing' && raw.src_peer_id === raw.dst_peer_id) {
      this.notificationService.error(
        this.translate.instant('RULES.MANAGEMENT.ERRORS.SAME_PEER')
      );
      return;
    }

    const payload: AccessRuleCreateRequest = {
      rule_type: raw.rule_type,
      src_peer_id:
        raw.rule_type === 'service'
          ? null
          : raw.src_peer_id || null,
      dst_peer_id: raw.rule_type === 'host' ? null : raw.dst_peer_id,
      target_host: raw.rule_type === 'host' ? raw.target_host.trim() : null,
      proto: raw.proto,
      listen_port:
        raw.rule_type === 'service' || raw.rule_type === 'host'
          ? Number(raw.listen_port)
          : null,
      port: Number(raw.port),
      is_active: this.isEditMode() ? (this.data.rule?.is_active ?? true) : true
    };

    this.isSubmitting.set(true);
    const request$ =
      this.isEditMode() && this.data.rule?.id
        ? this.ruleService.updateRule(this.data.spaceId, this.data.rule.id, payload)
        : this.ruleService.createRule(this.data.spaceId, payload);

    request$.subscribe({
      next: (saved) => {
        this.isSubmitting.set(false);
        this.notificationService.success(
          this.translate.instant(
            this.isEditMode()
              ? 'RULES.MANAGEMENT.NOTIFICATIONS.UPDATE_SUCCESS'
              : 'RULES.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS'
          )
        );
        this.dialogRef.close(saved);
      },
      error: () => {
        this.isSubmitting.set(false);
      }
    });
  }
}
