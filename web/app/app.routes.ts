import { Routes } from '@angular/router';
import { AdminLayoutComponent } from './layouts/admin-layout/admin-layout';
import { DashboardComponent } from './view/dashboard/dashboard';
import { SpacesComponent } from './view/spaces/spaces';
import { CallbackComponent } from './view/callback/callback';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  { path: 'callback', component: CallbackComponent },
  {
    path: '',
    component: AdminLayoutComponent,
    canActivate: [authGuard],
    children: [
      { path: 'dashboard', component: DashboardComponent },
      { path: 'spaces', component: SpacesComponent },
      { path: 'projects', redirectTo: 'spaces', pathMatch: 'full' },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' }
    ]
  },
  {
    path: '**',
    redirectTo: 'dashboard'
  }
];