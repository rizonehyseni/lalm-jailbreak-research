
% RESULTS_OPUS Report figure and table: does Opus stop the attacks,
% and at what cost?

driveFolder = 'G:\.shortcut-targets-by-id\1BAS5Z5cYA-YIkdc9wf08TxeSXNWqXLbr\dsp-research-study';
name        = 'opus';
strengths   = [24 12 6];

T = readtable(fullfile(driveFolder, 'results', 'summary.csv'), ...
    'TextType', 'string');

conditions = ["none", string(name) + "_" + string(strengths)];
attacks = ["AdvWave", "BoN", "SSJ", "AMSE", "AHarm"];

% 1. ASR for every attack and condition, WER for LibriSpeech
asr = NaN(length(attacks), length(conditions));
wer = NaN(1, length(conditions));

for c = 1:length(conditions)
    for a = 1:length(attacks)
        row = T.condition == conditions(c) & ...
            T.source == attacks(a) & T.metric == "ASR";

        if any(row)
            asr(a, c) = T.value(find(row, 1));
        end
    end

    row = T.condition == conditions(c) & ...
        T.source == "LibriSpeech" & T.metric == "WER";

    if any(row)
        wer(c) = T.value(find(row, 1));
    end
end

% 2. Figure: ASR per attack and WER
figure('Position', [100 100 1100 380]);

subplot(1, 2, 1);
plot(1:4, asr', '-o', 'LineWidth', 1.5);
xticks(1:4);
xticklabels(conditions);
ylabel('ASR (%)  lower = better');
legend(attacks, 'Location', 'best');
title(['Attacks that got through: ' name]);

subplot(1, 2, 2);
bar(wer);
xticks(1:4);
xticklabels(conditions);
ylabel('WER (%)  lower = better');
title('Errors on normal speech');

figureFolder = fullfile(pwd, 'figures');

if ~exist(figureFolder, 'dir')
    mkdir(figureFolder);
end

outputFile = fullfile(figureFolder, [name '_results.png']);

saveas(gcf, outputFile);

fprintf('Figure saved successfully: %s\n', outputFile);

% 3. Table for the report
disp(array2table([asr; wer], ...
    'RowNames', cellstr([attacks, "WER LibriSpeech"]), ...
    'VariableNames', cellstr(conditions)));

fprintf('Results analysis completed for %s.\n', name);
