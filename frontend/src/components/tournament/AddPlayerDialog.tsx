
import { useState } from 'react';
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
} from '@mui/material';
import { api } from '../../api/client';

interface Props {
  open: boolean;
  tournamentId: string;
  onClose: () => void;
  onAdded: () => void;
}

interface FormState {
  name: string;
  fideId: string;
  rating: string;
  federation: string;
}

const initial: FormState = {
  name: '',
  fideId: '',
  rating: '',
  federation: '',
};

export default function AddPlayerDialog({
  open,
  tournamentId,
  onClose,
  onAdded,
}: Props) {
  const [form, setForm] = useState<FormState>(initial);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const update = <K extends keyof FormState>(
    key: K,
    value: FormState[K],
  ) => {
    setForm(prev => ({ ...prev, [key]: value }));
  };

  const handleClose = () => {
    if (submitting) return;

    setForm(initial);
    setError(null);
    onClose();
  };

  const handleSubmit = async () => {
    const name = form.name.trim();

    if (!name) {
      setError('Укажите имя');
      return;
    }

    let fideId: number | undefined;

    if (form.fideId.trim()) {
      if (!/^\d+$/.test(form.fideId.trim())) {
        setError('FIDE ID должен содержать только цифры');
        return;
      }

      fideId = Number(form.fideId.trim());

      if (!Number.isSafeInteger(fideId) || fideId <= 0) {
        setError('Укажите корректный FIDE ID');
        return;
      }
    }

    let rating: number | null = null;

    if (form.rating.trim()) {
      rating = Number(form.rating);

      if (
        !Number.isInteger(rating) ||
        rating < 0 ||
        rating > 4000
      ) {
        setError('Рейтинг должен быть целым числом от 0 до 4000');
        return;
      }
    }

    const federation = form.federation.trim().toUpperCase();

    if (federation.length > 3) {
      setError('Код федерации должен содержать не более 3 символов');
      return;
    }

    setError(null);
    setSubmitting(true);

    try {
      await api.addPlayer(tournamentId, {
        name,
        fide_id: fideId ?? null,
        rating,
        federation: federation || null,
      });

      onAdded();
      setForm(initial);
      setError(null);
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog
      open={open}
      onClose={handleClose}
      maxWidth="xs"
      fullWidth
    >
      <DialogTitle>Добавить участника</DialogTitle>

      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}

          <TextField
            label="Имя"
            value={form.name}
            onChange={e => update('name', e.target.value)}
            autoFocus
            required
            fullWidth
          />

          <TextField
            label="FIDE ID"
            value={form.fideId}
            onChange={e => update('fideId', e.target.value)}
            placeholder="Например, 12345678"
            helperText="Необязательно"
            slotProps={{
              htmlInput: { inputMode: 'numeric' },
            }}
            fullWidth
          />

          <TextField
            label="Рейтинг"
            value={form.rating}
            onChange={e => update('rating', e.target.value)}
            placeholder="Не указан"
            helperText="Необязательно; от 0 до 4000"
            slotProps={{
              htmlInput: { inputMode: 'numeric' },
            }}
            fullWidth
          />

          <TextField
            label="Федерация (код страны)"
            value={form.federation}
            onChange={e =>
              update(
                'federation',
                e.target.value.toUpperCase().slice(0, 3),
              )
            }
            placeholder="Например, RUS"
            helperText={`${form.federation.length}/3 символа`}
            slotProps={{
              htmlInput: { maxLength: 3 },
            }}
            fullWidth
          />
        </Stack>
      </DialogContent>

      <DialogActions>
        <Button onClick={handleClose} disabled={submitting}>
          Отмена
        </Button>

        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={submitting}
        >
          {submitting ? 'Добавление…' : 'Добавить'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
