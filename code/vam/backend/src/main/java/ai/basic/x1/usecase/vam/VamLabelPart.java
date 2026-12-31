package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.LabelOp;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Batch;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Label;

import java.util.List;
import java.util.Map;

/**
 * Rules of the labels of one task kind, kept in a class of their own.
 * <p>
 * VamLabelUseCase has already checked the lock, the revisions, the id, the kind, the class, the source and the repeated client_op,
 * and it writes the labels, their versions and the history afterwards. A part only fills the label and refuses what is wrong
 * with {@link VamGeometry#invalid}, which cancels the whole request.
 */
interface VamLabelPart {

    /**
     * @return false while labels of this kind cannot be saved. The other methods are not called then, and a package skips the task.
     */
    boolean isReady();

    /**
     * Fills data, and assetKey and frames when the kind has them, of a new label. Other labels of the request may still be missing.
     */
    void create(Batch batch, Label label, LabelOp op);

    /**
     * Applies any operation except create. A deleted label only gets {@code deleted = true}, its data stays as it was.
     */
    void change(Batch batch, Label label, LabelOp op);

    /**
     * After the last operation, or the last record of an import: checks what concerns several labels, such as references
     * and the uploaded files. {@link Batch#touch} adds a label that changes although the request did not name it.
     */
    void finish(Batch batch);

    /**
     * After the labels were written and have their row id, for tables that point to them.
     */
    default void stored(Batch batch) {
    }

    /**
     * Fills a label from one record of labels.jsonl. The files of the package are in {@link Batch#files}.
     */
    void read(Batch batch, Label label, Map<String, Object> record);

    /**
     * Completes the records of labels.jsonl of one task and adds its files. Called for a task without labels as well.
     *
     * @param task   number of the task in the package
     * @param frozen the accepted version. A label with a file has it under "file" as path and sha256, and a points3d task has
     *               the file of each frame under "point_files"
     * @param lines  a record for each of its labels, in the same order
     * @param files  files of the package by path
     */
    void write(Object task, Map<String, Object> frozen, List<Map<String, Object>> lines, Map<String, byte[]> files);
}
