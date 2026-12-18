
import { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Button,
  Alert,
  Stack,
} from '@mui/material';
import { api } from '../../api/client';

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated?: () => void;
}

const initialForm = {
  username: '',
  password: '',
  fullName: '',
  organization: '',
};

export default function CreateJudgeDialog({
  open,
  onClose,
  onCreated,
}: Props) {
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const update = (field: keyof typeof initialForm, value: string) => {
    setForm(prev => ({ ...prev, [field]: value }));
  };

  const handleClose = () => {
    if (busy) return;
    setForm(initialForm);
    setError(null);
    onClose();
  };

  const handleSubmit = async () => {
    const username = form.username.trim();
    const fullName = form.fullName.trim();
    const organization = form.organization.trim();

    if (username.length < 3) {
      setError('Логин должен содержать минимум 3 символа');
      return;
    }

    if (form.password.length < 6) {
      setError('Пароль должен содержать минимум 6 символов');
      return;
    }

    if (fullName.length < 2) {
      setError('Укажите ФИО');
      return;
    }

    if (organization.length < 2) {
      setError('Укажите организацию');
      return;
    }

    setBusy(true);
    setError(null);

    try {
      await api.createJudge({
        username,
        password: form.password,
        full_name: fullName,
        organization,
      });

      setForm(initialForm);
      onCreated?.();
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog
      open={open}
      onClose={handleClose}
      maxWidth="xs"
      fullWidth
    >
      <DialogTitle>Новый судья</DialogTitle>

      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}

          <TextField
            label="Логин"
            value={form.username}
            onChange={e => update('username', e.target.value)}
            autoComplete="username"
            required
            fullWidth
          />

          <TextField
            label="Пароль"
            type="password"
            value={form.password}
            onChange={e => update('password', e.target.value)}
            autoComplete="new-password"
            required
            fullWidth
          />

          <TextField
            label="ФИО"
            value={form.fullName}
            onChange={e => update('fullName', e.target.value)}
            required
            fullWidth
          />

          <TextField
            label="Организация"
            value={form.organization}
            onChange={e => update('organization', e.target.value)}
            required
            fullWidth
          />
        </Stack>
      </DialogContent>

      <DialogActions>
        <Button onClick={handleClose} disabled={busy}>
          Отмена
        </Button>

        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={busy}
        >
          {busy ? 'Создание…' : 'Создать'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
