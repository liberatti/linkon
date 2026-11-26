import { Routes } from '@angular/router';
import { AdminLayoutComponent } from './layouts/admin-layout/admin-layout';
import { DashboardComponent } from './view/dashboard/dashboard';
import { SpacesComponent } from './view/spaces/spaces';
import { PeersComponent } from './view/peers/peers';
import { RulesComponent } from './view/rules/rules';
import { ConfigComponent } from './view/config/config';
import { UsersComponent } from './view/users/users';
import { LoginComponent } from './view/login/login';
import { RegisterComponent } from './view/register/register';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  { path: 'login', component: LoginComponent },
  { path: 'register', component: RegisterComponent },
  {
    path: '',
    component: AdminLayoutComponent,
    canActivate: [authGuard],
    children: [
      { path: 'dashboard', component: DashboardComponent },
      { path: 'spaces', component: SpacesComponent },
      { path: 'peers', component: PeersComponent },
      { path: 'rules', component: RulesComponent },
      { path: 'config', component: ConfigComponent },
      { path: 'users', component: UsersComponent },
      { path: 'projects', redirectTo: 'spaces', pathMatch: 'full' },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' }
    ]
  },
  {
    path: '**',
    redirectTo: 'dashboard'
  }
];
