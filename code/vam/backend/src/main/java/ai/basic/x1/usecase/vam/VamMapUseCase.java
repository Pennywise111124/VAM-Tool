package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.dto.vam.VamRequests.LabelOp;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Batch;
import ai.basic.x1.usecase.vam.VamLabelUseCase.Label;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * Labels of HD map tasks, kinds lane, boundary, map_area and map_point. They belong to the whole segment and refer to each other,
 * see docs/06_Geometry_HDMap/15_HDMap.md. Saving is not written yet, so nothing is accepted until isReady returns true.
 */
@Component
public class VamMapUseCase implements VamLabelPart {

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
