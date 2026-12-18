export type UserRole = 'admin' | 'viewer' | 'judge';

export type TournamentType = 'swiss' | 'round-robin' | 'match' | 'knockout';
export type TournamentStatus = 'draft' | 'registration' | 'active' | 'finished';
export type RoundStatus = 'pending' | 'in-progress' | 'completed';
export type MatchResult = '1-0' | '0-1' | '½-½' | '*' | 'bye';

export interface TimeControl {
  baseMinutes: number;
  incrementSeconds: number;
  label?: string;
}

export interface Player {
  id: string;
  name: string;
  rating: number;
  federation: string;
  isActive: boolean;   // false == dq
}

export interface Match {
  id: string;
  boardNumber: number;
  whitePlayerId: string;
  blackPlayerId: string | null;   // null == bye
  result: MatchResult;
  resultEdited?: boolean;
}

export interface Round {
  number: number;
  status: RoundStatus;
  matches: Match[];
  announcedAt: string | null;
  isTiebreak?: boolean;
}

export interface Tournament {
  id: string;
  name: string;
  type: TournamentType;
  status: TournamentStatus;
  useRating: boolean;
  startDate: string;        // ISO
  endDate?: string;
  startTime?: string;
  timeControl: TimeControl;
  location: string;
  totalRounds: number;
  maxPlayers?: number;
  playersCount?: number;
  players: Player[];
  rounds: Round[];
  registrationUrl?: string;
  closedEarly?: boolean;
  judges?: User[];
}

export interface User {
  id: string;
  username: string;
  role: UserRole;
  full_name?: string | null;
  organization?: string | null;
  is_active?: boolean;
}

export interface CreateJudgeData {
  username: string;
  password: string;
  full_name: string;
  organization: string;
}

export type Judge = User;