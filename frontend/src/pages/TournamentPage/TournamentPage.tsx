
import { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  Tab,
  Tabs,
  Typography,
} from '@mui/material';
import PersonAddAlt1Icon from '@mui/icons-material/PersonAddAlt1';
import PersonRemoveIcon from '@mui/icons-material/PersonRemove';
import { Outlet, useLocation, useNavigate, useParams } from 'react-router-dom';
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';

import { useTournament } from '../../hooks/useTournament';
import { useAuth } from '../../hooks/useAuth';
import { api } from '../../api/client';
import type { Judge } from '../../types';

import { formatTimeControl, getTimeControlCategory, categoryLabels } from '../../utils/timeControl';
import { exportTournamentToExcel } from '../../utils/exportExcel';
import { exportTournamentToPdf } from '../../utils/exportPdf';
import TournamentActions from '../../components/tournament/TournamentActions';
import CreateJudgeDialog from '../../components/admin/CreateJudgeDialog';
import AnimatedTabPanel from '../../components/AnimatedTabPanel';

const mainTabs = [
  { label: 'Главная', path: '' },
  { label: 'Участники', path: 'players' },
  { label: 'Итоги', path: 'results' },
];

const statusLabels = {
  draft: 'Черновик',
  registration: 'Регистрация открыта',
  active: 'Идёт',
  finished: 'Завершён',
} as const;

const statusColors = {
  draft: 'default',
  registration: 'secondary',
  active: 'success',
  finished: 'info',
} as const;

export default function TournamentPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const { isAdmin, isJudge } = useAuth();
  const { tournament, loading, error, refetch } = useTournament(id);

  const [judges, setJudges] = useState<Judge[]>([]);
  const [selectedJudgeId, setSelectedJudgeId] = useState('');
  const [judgesLoading, setJudgesLoading] = useState(false);
  const [judgeError, setJudgeError] = useState<string | null>(null);
  const [judgeBusy, setJudgeBusy] = useState(false);
  const [createJudgeOpen, setCreateJudgeOpen] = useState(false);

  const loadJudges = async () => {
    if (!isAdmin) return;

    setJudgesLoading(true);
    setJudgeError(null);

    try {
      const result = await api.getJudges();
      setJudges(result.filter(judge => judge.is_active !== false));
    } catch (e) {
      setJudgeError(e instanceof Error ? e.message : String(e));
    } finally {
      setJudgesLoading(false);
    }
  };

  // Load the available judge accounts when an admin opens a tournament.
  // The effect is placed in a child component below to keep hook order stable.
  if (loading) return <CircularProgress />;
  if (error) return <Alert severity="error">{error}</Alert>;
  if (!tournament) return <Alert severity="error">Турнир не найден</Alert>;

  const base = `/tournaments/${id}`;
  const roundMatch = pathname.match(/\/rounds\/(\d+)/);
  const currentRound = roundMatch ? Number(roundMatch[1]) : null;

  const activeMainTab = mainTabs.find(t =>
    t.path === ''
      ? pathname === base
      : pathname.startsWith(`${base}/${t.path}`),
  )?.path ?? '';

  const category = getTimeControlCategory(tournament.timeControl);
  const visibleRounds = tournament.rounds.filter(r => r.announcedAt !== null);
  const showRoundsRow = visibleRounds.length > 0;

  const assignedJudges = tournament.judges ?? [];
  const assignedJudgeIds = new Set(assignedJudges.map(judge => judge.id));
  const availableJudges = judges.filter(
    judge => !assignedJudgeIds.has(judge.id),
  );

  const assignSelectedJudge = async () => {
    if (!id || !selectedJudgeId) return;

    setJudgeBusy(true);
    setJudgeError(null);

    try {
      await api.assignJudge(id, selectedJudgeId);
      setSelectedJudgeId('');
      await refetch();
    } catch (e) {
      setJudgeError(e instanceof Error ? e.message : String(e));
    } finally {
      setJudgeBusy(false);
    }
  };

  const removeAssignedJudge = async (judgeId: string) => {
    if (!id) return;

    setJudgeBusy(true);
    setJudgeError(null);

    try {
      await api.removeJudge(id, judgeId);
      await refetch();
    } catch (e) {
      setJudgeError(e instanceof Error ? e.message : String(e));
    } finally {
      setJudgeBusy(false);
    }
  };

  return (
    <Box>
      <Stack
        direction="row"
        sx={{
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          mb: 1,
        }}
      >
        <Stack direction="row" spacing={1}>
          <Chip
            label={statusLabels[tournament.status]}
            color={statusColors[tournament.status]}
            size="small"
          />
          <Chip
            label={categoryLabels[category]}
            variant="outlined"
            size="small"
          />
        </Stack>

        <Stack direction="row" spacing={0.5}>
          <IconButton
            size="small"
            onClick={() => exportTournamentToExcel(tournament)}
            title="Скачать Excel"
          >
            <DownloadIcon fontSize="small" />
          </IconButton>
          <IconButton
            size="small"
            onClick={() => exportTournamentToPdf(tournament)}
            title="Скачать PDF"
          >
            <PictureAsPdfIcon fontSize="small" />
          </IconButton>
        </Stack>
      </Stack>

      <Typography variant="h4">{tournament.name}</Typography>

      <Typography
        variant="body2"
        sx={{ color: 'text.secondary', mt: 0.5, mb: 3 }}
      >
        {tournament.location} · {tournament.startDate}
        {tournament.endDate ? ` — ${tournament.endDate}` : ''} ·
        Контроль: {formatTimeControl(tournament.timeControl)} ·
        Туров: {tournament.totalRounds}
      </Typography>

      {isAdmin || isJudge && (
        <TournamentActions tournament={tournament} onRefetch={refetch} />
      )}

      <Paper variant="outlined" sx={{ p: 2, my: 3 }}>
        <Stack
          direction="row"
          sx={{
            gap: 2,
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
          }}
        >
          <Typography variant="h6">Судьи турнира</Typography>

          {isAdmin && (
            <Button
              startIcon={<PersonAddAlt1Icon />}
              onClick={() => setCreateJudgeOpen(true)}
            >
              Создать судью
            </Button>
          )}
        </Stack>

        {assignedJudges.length === 0 ? (
          <Typography color="text.secondary" sx={{ mt: 1 }}>
            Судьи пока не назначены.
          </Typography>
        ) : (
          <Stack spacing={1} sx={{ mt: 2 }}>
            {assignedJudges.map(judge => (
              <Stack
                direction="row"
                sx={{
                  gap: 2,
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                }}
              >
                <Box>
                  <Typography>
                    {judge.full_name || judge.username}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    @{judge.username}
                    {judge.organization ? ` · ${judge.organization}` : ''}
                  </Typography>
                </Box>

                {isAdmin && (
                  <IconButton
                    aria-label={`Снять судью ${judge.username}`}
                    title="Снять с турнира"
                    color="error"
                    disabled={judgeBusy}
                    onClick={() => removeAssignedJudge(judge.id)}
                  >
                    <PersonRemoveIcon />
                  </IconButton>
                )}
              </Stack>
            ))}
          </Stack>
        )}

        {isAdmin && (
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={1}
            sx={{ mt: 2 }}
          >
            <FormControl fullWidth size="small">
              <InputLabel id="assign-judge-label">
                Назначить судью
              </InputLabel>
              <Select
                labelId="assign-judge-label"
                label="Назначить судью"
                value={selectedJudgeId}
                onOpen={() => {
                  if (judges.length === 0) void loadJudges();
                }}
                onChange={e => setSelectedJudgeId(e.target.value)}
              >
                {availableJudges.map(judge => (
                  <MenuItem key={judge.id} value={judge.id}>
                    {judge.full_name || judge.username}
                    {' — @'}{judge.username}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Button
              variant="contained"
              disabled={!selectedJudgeId || judgeBusy}
              onClick={assignSelectedJudge}
            >
              Назначить
            </Button>
          </Stack>
        )}

        {judgesLoading && (
          <CircularProgress size={20} sx={{ mt: 1 }} />
        )}

        {isAdmin && availableJudges.length === 0 && !judgesLoading && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            {judges.length === 0
              ? 'Нет доступных судей. Создайте учётную запись судьи.'
              : 'Все доступные судьи уже назначены.'}
          </Typography>
        )}

        {judgeError && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {judgeError}
          </Alert>
        )}
      </Paper>

      <CreateJudgeDialog
        open={createJudgeOpen}
        onClose={() => setCreateJudgeOpen(false)}
        onCreated={() => {
          void loadJudges();
        }}
      />

      <Tabs
        value={activeMainTab}
        onChange={(_, value) =>
          navigate(`${base}/${value}`.replace(/\/$/, ''))
        }
        sx={{ borderBottom: 1, borderColor: 'divider' }}
      >
        {mainTabs.map(t => (
          <Tab key={t.path} label={t.label} value={t.path} />
        ))}
      </Tabs>

      {showRoundsRow && (
        <Tabs
          value={currentRound ?? false}
          onChange={(_, value) => navigate(`${base}/rounds/${value}`)}
          variant="scrollable"
          scrollButtons="auto"
          sx={{
            borderBottom: 1,
            borderColor: 'divider',
            mb: 3,
            minHeight: 36,
            '& .MuiTab-root': {
              minHeight: 36,
              py: 0.5,
              textTransform: 'none',
              fontSize: '0.875rem',
            },
          }}
        >
          {visibleRounds.map(r => (
            <Tab
              key={r.number}
              value={r.number}
              label={`Раунд ${r.number}/${tournament.totalRounds}`}
            />
          ))}
        </Tabs>
      )}

      <Box sx={{ mt: showRoundsRow ? 0 : 3 }}>
        <AnimatedTabPanel
          tabKey={`${activeMainTab}-${currentRound ?? ''}`}
        >
          <Outlet context={{ tournament, refetch, round: currentRound }} />
        </AnimatedTabPanel>
      </Box>
    </Box>
  );
}
