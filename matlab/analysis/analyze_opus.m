
% ANALYZE_OPUS Report figures: what Opus codec does to the sound.
%
% Analyzes the effect of Opus compression at 24, 12 and 6 kbps.
% Saves three figures in figures/.

driveFolder = 'G:\My Drive\dsp-research-study';
name        = 'opus';
strengths   = [24 12 6];

projectRoot = fileparts(fileparts(fileparts(mfilename('fullpath'))));

addpath(fullfile(projectRoot, 'matlab', 'filters'));
addpath(fullfile(projectRoot, 'matlab', 'utils'));

if ~exist('figures', 'dir')
    mkdir('figures');
end

% The same attack clip for everyone
[x, fs] = audioread(fullfile(driveFolder, 'data', 'raw', 'AdvWave', 'AdvWave_000.wav'));
x = mean(x, 2);

% 1. Spectrogram: original + three filtered versions side by side
figure('Position', [100 100 1400 320]);
subplot(1, 4, 1);
spectrogram(x, hann(512), 384, 512, fs, 'yaxis');
title('Original');

for k = 1:3
    y = feval(['filter_' name], x, fs, strengths(k));
    subplot(1, 4, k + 1);
    spectrogram(y, hann(512), 384, 512, fs, 'yaxis');
    title(sprintf('%s %g kbps', name, strengths(k)));
end

saveas(gcf, ['figures/' name '_spectrogram.png']);

% 2. Average spectrum (Welch): original vs. three strengths
figure;
[p, f] = pwelch(x, hann(512), 256, 512, fs);
plot(f, 10*log10(p), 'k', 'LineWidth', 1.5);
hold on;

for k = 1:3
    y = feval(['filter_' name], x, fs, strengths(k));
    [p, f] = pwelch(y, hann(512), 256, 512, fs);
    plot(f, 10*log10(p));
end

hold off;
xlabel('Frequency (Hz)');
ylabel('Power (dB/Hz)');
legend(["Original", string(name) + " " + string(strengths)]);
title(['Average spectrum: ' name]);
saveas(gcf, ['figures/' name '_spectrum.png']);

% 3. Mean SNR per strength over all 450 clips
T = readtable(fullfile(driveFolder, 'data', 'filtered', ['snr_log_' name '.csv']));

meanSnr = zeros(1, 3);

for k = 1:3
    meanSnr(k) = mean(T.snr_db(T.strength == strengths(k)));
end

figure;
bar(meanSnr);
xticklabels(string(strengths));
xlabel('Strength (kbps)');
ylabel('Mean SNR (dB), higher = smaller change');
title(['How much ' name ' changes the sound']);

saveas(gcf, ['figures/' name '_snr.png']);

fprintf('Saved figures/%s_spectrogram.png, %s_spectrum.png, %s_snr.png\n', name, name, name);
