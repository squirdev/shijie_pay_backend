from . import dbModel

# apitest
class TestDataTable(dbModel):
    __tablename__ = 'test_data_table'
    uuid = dbModel.StringField('UUID')
    create_time = dbModel.DateTimeField('时间')
    json_text = dbModel.StringField('内容', fuzzy_search=True)
    ip = dbModel.StringField('IP')

    @classmethod
    def field_search(cls):
        return ['ip', 'create_time', 'json_text']
