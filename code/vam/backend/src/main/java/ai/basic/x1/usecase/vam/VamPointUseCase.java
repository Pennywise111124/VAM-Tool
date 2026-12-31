package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.LabelOp;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Batch;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Label;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * Labels of 3D segmentation tasks, kind points3d. One file for each frame says which point belongs to which object,
 * see docs/03_Data/09_Du_lieu.md. Saving is not written yet, so nothing is accepted until isReady returns true.
 * <p>
 * An upload has only been unpacked and measured in whole points. Before a file is used, compare its length with the
 * point cloud of the frame, and compare its objects with the labels of the request.
 */
@Component
public class VamPointUseCase implements VamLabelPart {

    @Override
    public boolean isReady() {
        return false;
    }

    @Override
    public void create(Batch batch, Label label, LabelOp op) {
        throw new UnsupportedOperationException();
    }

    @Override
    public void change(Batch batch, Label label, LabelOp op) {
        throw new UnsupportedOperationException();
    }

    @Override
    public void finish(Batch batch) {
        throw new UnsupportedOperationException();
    }

    @Override
    public void read(Batch batch, Label label, Map<String, Object> record) {
        throw new UnsupportedOperationException();
    }

    @Override
    public void write(Object task, Map<String, Object> frozen, List<Map<String, Object>> lines, Map<String, byte[]> files) {
        throw new UnsupportedOperationException();
    }
}
