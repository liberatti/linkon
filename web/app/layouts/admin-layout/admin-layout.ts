import { Component, inject, signal, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, Router } from '@angular/router';
import { BreakpointObserver, Breakpoints } from '@angular/cdk/layout';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatListModule } from '@angular/material/list';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatDividerModule } from '@angular/material/divider';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { Subscription } from 'rxjs';
import { User } from '../../models/oauth';
import { Project } from '../../models/project';
import { OAuthService } from '../../services/oauth.service';
import { ProjectService } from '../../services/project.service';
import { ProjectDialogComponent } from '../../components/project-dialog/project-dialog.component';

@Component({
  selector: 'app-admin-layout',
  standalone: true,
  imports: [
    CommonModule,
    RouterModule,
    MatSidenavModule,
    MatListModule,
    MatToolbarModule,
    MatIconModule,
    MatButtonModule,
    MatTooltipModule,
    MatDividerModule,
    MatDialogModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './admin-layout.html',
  styleUrls: ['./admin-layout.css']
})
export class AdminLayoutComponent implements OnInit, OnDestroy {
  private oauthService = inject(OAuthService);
  private projectService = inject(ProjectService);
  private dialog = inject(MatDialog);
  private breakpointObserver = inject(BreakpointObserver);
  private router = inject(Router);

  readonly isMobile = signal<boolean>(false);
  readonly sidenavOpened = signal<boolean>(true);
  readonly isCollapsed = signal<boolean>(false);
  readonly currentUser = signal<User | null>(null);
  readonly selectedProject = this.projectService.selectedProject;

  private bpSubscription?: Subscription;

  ngOnInit(): void {
    // Load persisted collapse preference on desktop
    const savedCollapsed = localStorage.getItem('linkon_sidebar_collapsed');
    if (savedCollapsed !== null) {
      this.isCollapsed.set(savedCollapsed === 'true');
    }

    // Load current user for profile display (cached fallback + fresh fetch from /userinfo)
    const cached = this.oauthService.currentUser;
    if (cached) {
      this.currentUser.set(cached);
    }
    if (this.oauthService.isAuthenticated()) {
      this.oauthService.userInfo().subscribe({
        next: (user) => {
          if (user) {
            this.currentUser.set(user);
          }
        },
        error: () => {}
      });

      // Load user projects and auto-select the first one if none selected
      this.projectService.loadProjects().subscribe({
        error: () => {}
      });
    }


    // Responsive breakpoint at 960px (mobile + tablets)
    this.bpSubscription = this.breakpointObserver
      .observe(['(max-width: 960px)'])
      .subscribe(result => {
        const mobile = result.matches;
        this.isMobile.set(mobile);
        if (mobile) {
          this.sidenavOpened.set(false);
        } else {
          this.sidenavOpened.set(true);
        }
      });
  }

  ngOnDestroy(): void {
    this.bpSubscription?.unsubscribe();
  }

  toggleSidebar(): void {
    this.sidenavOpened.update(val => !val);
  }

  toggleCollapse(): void {
    this.isCollapsed.update(val => {
      const next = !val;
      if (!this.isMobile()) {
        localStorage.setItem('linkon_sidebar_collapsed', String(next));
      }
      return next;
    });
  }

  onNavClick(): void {
    if (this.isMobile()) {
      this.sidenavOpened.set(false);
    }
  }

  getUserInitial(): string {
    const user = this.currentUser();
    const initialSource = user?.given_name || user?.firstName || user?.name || user?.preferred_username || user?.username || '';
    return initialSource ? initialSource.trim().charAt(0).toUpperCase() : '';
  }

  getUserDisplayName(): string {
    const user = this.currentUser();
    if (!user) {
      return '';
    }
    const fullName = [user.given_name || user.firstName, user.family_name || user.lastName]
      .filter(Boolean)
      .join(' ')
      .trim();
    return fullName || user.name || user.preferred_username || user.username || user.email || '';
  }

  openProjectDialog(): void {
    const dialogRef = this.dialog.open(ProjectDialogComponent, {
      width: '460px',
      maxWidth: '92vw',
      data: {
        selectedProject: this.selectedProject()
      }
    });

    dialogRef.afterClosed().subscribe((result: Project | undefined) => {
      if (result) {
        this.projectService.setSelectedProject(result);
      }
    });
  }

  getProjectInitial(): string {
    const project = this.selectedProject();
    return (project?.name || 'P').trim().charAt(0).toUpperCase();
  }

  logout(): void {
    this.oauthService.logout();
  }
}
