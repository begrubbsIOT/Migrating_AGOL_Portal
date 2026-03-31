from arcgis.gis import GIS
from arcgis.features import FeatureLayerCollection
import pandas as pd
import base64
import datetime
import requests

gis = GIS("home", expiration=9999)


#Global Variables
print(str(datetime.datetime.now()))

#Get Items to clone from a group
GLOBAL_SOURCE_GROUP_WITH_ITEMS = ""

#Search Query on source GIS - Only Feature Layers are returned -- This approach left in for debugging.  Cell commented out.
GLOBAL_SEARCH_QUERY = 'owner: '
#Number of Items to search for in source GIS
GLOBAL_MAX_SEARCH_ITEMS = 5

#Overwrite existing hosted layer on target GIS (CURRENTLY APPLIES TO HOSTED LAYERS ONLY, NOT VIEWS)
GLOBAL_KEEP_EXISTING_ITEMS = True

#Edit GLOBAL_<environment>_STATUS as needed.  Specify one 'SOURCE' and one 'TARGET'.

#AGO - If Running in AGO, use gis reference above - Not used in this script
GLOBAL_AGO_STATUS = 'SOURCE'
GLOBAL_AGO_URL = r''
GLOBAL_AGO_CLIENTID = ''
GLOBAL_AGO_USER = ''
GLOBAL_AGO_PASS = ''

#New Prod Portal
GLOBAL_NEWPROD_STATUS = 'TARGET'
GLOBAL_NEWPROD_URL = r''
GLOBAL_NEWPROD_CLIENTID = ''
GLOBAL_NEWPROD_USER = ''
GLOBAL_NEWPROD_PASS = ''

#Legacy Prod Portal
GLOBAL_PROD_STATUS = ''
GLOBAL_PROD_URL = ''
GLOBAL_PROD_CLIENTID = ''
GLOBAL_PROD_USER = ''
GLOBAL_PROD_PASS = ''

#Test Portal
GLOBAL_TEST_STATUS= ''
GLOBAL_TEST_URL = ''
GLOBAL_TEST_CLIENTID = ''
GLOBAL_TEST_USER = ''
GLOBAL_TEST_PASS = ''




#Set source and target GIS
if GLOBAL_PROD_STATUS == 'SOURCE':
    GIS_SOURCE = GIS(GLOBAL_PROD_URL, GLOBAL_PROD_USER, GLOBAL_PROD_PASS)
elif GLOBAL_TEST_STATUS == 'SOURCE':
    GIS_SOURCE = GIS(GLOBAL_TEST_URL, GLOBAL_TEST_USER, GLOBAL_TEST_PASS)
elif GLOBAL_NEWPROD_STATUS == 'SOURCE':
    GIS_SOURCE = GIS(GLOBAL_NEWPROD_URL, GLOBAL_NEWPROD_USER, GLOBAL_NEWPROD_PASS)
elif GLOBAL_AGO_STATUS == 'SOURCE':
    GIS_SOURCE = GIS(GLOBAL_AGO_URL,GLOBAL_AGO_USER,GLOBAL_AGO_PASS)
    
if GLOBAL_TEST_STATUS == 'TARGET':
    GIS_TARGET = GIS(GLOBAL_TEST_URL, GLOBAL_TEST_USER, GLOBAL_TEST_PASS)
elif GLOBAL_NEWPROD_STATUS == 'TARGET':
    GIS_TARGET = GIS(GLOBAL_NEWPROD_URL, GLOBAL_NEWPROD_USER, GLOBAL_NEWPROD_PASS)
elif GLOBAL_PROD_STATUS == 'TARGET':
    GIS_TARGET = GIS(GLOBAL_PROD_URL, GLOBAL_PROD_USER, GLOBAL_PROD_PASS)
elif GLOBAL_AGO_STATUS == 'TARGET':
    GIS_TARGET = GIS(GLOBAL_AGO_URL,GLOBAL_AGO_USER,GLOBAL_AGO_PASS)




#Create list of ID's to clone and read in here

#List for tracking items to clone
flItems = []

#Items to clone are placed into an ArcGIS Group by user.  Search group and get items in the group.
groups = GIS_SOURCE.groups.search(query = GLOBAL_SOURCE_GROUP_WITH_ITEMS)
for group in groups:
    for group_item in group.content():
        flItems.append(group_item)
        print(group_item.title)    




#Collect Views

ViewCollection = []
LyrDefCollection = []  #just in case we need it as its own list - currently populated but unused

#Loop through feature layer items
for flItem in flItems:
    print('Working on item ' + flItem.id + '...')
    
    #Ensure this is a feature layer - we are only handling feature layers.  If it's not, skip to next item.
    if flItem.type != 'Feature Service':
        print('   Skipping item. Item is not a feature service.')
        continue
    
    #Ensure this a hosted layer and not a view layer.  Since views can't be cloned per Esri limitation, we are collection
    #information about each view of a hosted feature layer in order to recreate the view of the cloned layer.
    #If it's a view layer, skip to next item.  Views are handled per hosted layer.
    #isView property only exists if it is a view, so need to test if property exists.
    fc = FeatureLayerCollection.fromitem(flItem)
    for p in fc.properties:
        if p == 'isView':
            if fc.properties.isView == True:
                print('   Skipping item. Item is a feature view.')
                continue
        
    #Clone the item.  If clone fails, go to the next item
    try:


        print(str(datetime.datetime.now()))
        GIS_TARGET.content.clone_items([flItem], search_existing_items=GLOBAL_KEEP_EXISTING_ITEMS, preserve_item_id=False)
        print('   Hosted layer successfully cloned or already exists.')
    except Exception as e:
        print('   There was an error cloning the hosted layer.')
        print (e)
        continue
    

    #Get a list of views for this item
    print('Collecting View items...')
    print(str(datetime.datetime.now()))
    viewItems = flItem.view_manager.list()
    print('   Number of views for the item: ' + str(len(viewItems)))
    

      
    print("environments reauthenticated")

    #Loop through views
    for viewItem in viewItems:
        print('   Collecting info on view: ' + viewItem.id)
        print(str(datetime.datetime.now()))



        #View FeatureCollection
        viewFC = FeatureLayerCollection.fromitem(viewItem)
        
        #Selected properites to keep.  There may be other properties that are useful to keep.
        #List of properties available at: https://developers.arcgis.com/rest/users-groups-and-items/item/
        viewDict = {}
        
        #Create item level properties
        viewDict['ParentID'] = flItem.id
        viewDict['ViewID'] = viewItem.id
        viewDict['Owner'] = viewItem.owner
        viewDict['ViewName'] = viewItem.name #on create
        viewDict['ViewTitle'] = viewItem.title 
        viewDict['ViewSnippet'] = viewItem.snippet #on create
        viewDict['ViewDescription'] = viewItem.description #on create
        viewDict['ViewTags'] = viewItem.tags #on create
        viewDict['ViewAccessInfo'] = viewItem.accessInformation
        viewDict['ViewLicenseInfo'] = viewItem.licenseInfo
        viewDict['ViewAccess'] = viewItem.access
        viewDict['Categories'] = viewItem.categories
        viewDict['Protected'] = viewItem.protected
        


        #Capture thumbnail
        thumbnail = viewItem.get_thumbnail()
        if thumbnail is None:
            viewDict['Thumbnail'] = 'None'
        else:
            thumbnail64 = base64.b64encode(viewItem.get_thumbnail())
            viewDict['Thumbnail'] = 'data:image/png;base64,' + thumbnail64.decode()
        
        #Capture metadata.
        #All featurelayer items appear to have metadata instead of NOTHING - e.g. .metadata will provide html representation of no data
        #If metadata acually exists then .metadata will provide path.  Read contents from file path
        md = viewItem.metadata
        if md == f'/tmp/metadata.xml':
            viewDict['Metadata'] = open(md, 'r').read()
        else:
            viewDict['Metadata'] = 'None'
        
        #Create key/values that match the property keys of the service level rest endpoint
        serviceprops = {}
        serviceprops['capabilities'] = viewFC.properties.capabilities
        viewDict['ViewCapabilities'] = viewFC.properties.capabilities #save here too for explicitly defining when recreating view
        
        #Update the defDict to include the nested prop dictionaries
        viewDict['ServiceProps'] = serviceprops
        
        #Get all layer level definitions and handle below
        defparams = flItem.view_manager.get_definitions(viewItem)
        
        #print(viewItem.thumbnail)
        #print('metadata')
        #print(viewItem.metadata)
        
        #view-specific list of lyr def dictionaries
        viewLyrDefsList = []

        if GLOBAL_AGO_STATUS == 'SOURCE':
            GIS_SOURCE = GIS(GLOBAL_AGO_URL,GLOBAL_AGO_USER,GLOBAL_AGO_PASS)
            
        if GLOBAL_NEWPROD_STATUS == 'TARGET':
            GIS_TARGET = GIS(GLOBAL_NEWPROD_URL, GLOBAL_NEWPROD_USER, GLOBAL_NEWPROD_PASS)        
        
        #Loop through list of viewlayerdefparameters
        for defparam in defparams:

        
            
            print('      Collecting info on view layer: ' + str(defparam.layer.properties.get('id')))
            print(str(datetime.datetime.now()))
            #print(defparam.layer.properties)
            
            #Select properties to keep from sublayers within the view.  There may be other properties that are useful to keep.
            defDict = {}
            
            #Some metadata type info about the definition
            defDict['ViewID'] = viewItem.id
            defDict['LayerID'] = defparam.layer.properties.get('id')
            defDict['LayerName'] = defparam.layer.properties.get('name')
            
            #Create key/values that match the property keys of the layer level rest endpoint
            layerprops = {}
            q = defparam.query_definition
            if q != None:
                layerprops['viewDefinitionQuery'] = q #property key matches rest key
            layerprops['fields'] = defparam.fields #property key matches rest key
            layerprops['drawingInfo'] = defparam.layer.properties.get('drawingInfo') #property key matches rest key
            
            #Update the defDict to include the nested prop dictionaries
            defDict['LayerProps'] = layerprops
            
            #Append this def dictionary to a list of view specific layer defs
            viewLyrDefsList.append(defDict)
            
            #Append this def dictionary to a list of all layer defs - this is here just in case we need it
            LyrDefCollection.append(defDict)
        
        #Update this view's dictionary to include a nested list of lyr def dictionaries
        viewDict['LayerDefs'] = viewLyrDefsList
        
        #Append this view's dictionary to list of views to recreate
        ViewCollection.append(viewDict)
    
    #Done with item
    print('   Completed with cloning and collecting view info.')
    print(str(datetime.datetime.now()))

#Check output
#These can be converted to a pandas dataframe and saved to a file if we want retain what is captured and then step through
#display(ViewCollection)
#display(LyrDefCollection)






#Create Views on Target GIS
print(str(datetime.datetime.now()))

from arcgis.features import FeatureLayer

viewitem = None

#Loop through all views captured in collection process
for v in ViewCollection:
    print('Working on Target View: ' + v.get('ViewID') )
    print(str(datetime.datetime.now()))
    
    viewexists = False
    #Check to see if view already exists on target GIS.  If it exists, it must either be deleted first or skip view creation
    #Overwrite isn't supported on IGIO's GIS version.  Instead make sure view doesn't already exist
    #There's probably a more eloquent way to check for item existance, but whatever
    try:
        viewitem = GIS_TARGET.content.get(v.get('ViewID'))
        #If it exists then let's just skip for now.  Can write a delete option later.
        print('   Already exists.  Skipping item creation.')
        viewexists = True
        #continue
    except:
        viewexists = False
        print('   Target view does not already exist.  Proceeding...')
    
    
    #Get the partent (hosted layer) of the view
    t = v.get('ParentID')
    iois = GIS_TARGET.content.search(query=f"id: {t}")
    
    #There should only be one parent (hosted layer) for this loop
    for ioi in iois:
        
        #Generate the view
        if viewexists == False:
            print('   Generating view...')
            NEWview = ioi.view_manager.create(name=v.get('ViewName'),
                                              set_item_id=v.get('ViewID'),
                                              preserve_layer_ids = True,
                                              updateable=True,
                                              allow_schema_changes=True,
                                              capabilities=v.get('ViewCapabilities'),
                                              description=v.get('ViewDescription'),
                                              tags=v.get('ViewTags'),
                                              snippet=v.get('ViewSnippet'))
        else:
            NEWview = viewitem
        
        #Update indviudal layer definitions in view
        print('   Updating view...')
        
        #Update various item properties
        #Missing Categories and Protected properties
        NewProps = {}
        NewProps['title'] = v.get('ViewTitle')
        NewProps['accessInformation'] = v.get('ViewAccessInfo')
        NewProps['licenseInfo'] = v.get('ViewLicenseInfo')
        NewProps['access'] = v.get('ViewAccess')
        
        NEWview.update(item_properties=NewProps)
        
        #Update Thumbnail
        NEWview.update_thumbnail(encoded_image=v.get('Thumbnail'))
        
        #Update Metadata
        if v.get('Metadata') != 'None':
            NEWview.metadata = v.get('Metadata')
        
        #Update FeatureCollection level (View Service) definitions
        #Not needed yet
        #ServiceUpdatesToSend = v.get('ServiceProps')
        #viewFC = FeatureLayerCollection.fromitem(NEWview)
        #viewFC.manager.update_definition(ServiceUpdatesToSend)
        
        lyrdefs = v.get('LayerDefs')
        for lyrdef in lyrdefs:
            #Get the list of layer defitions for this view and build the update definition dictionary to send to rest endpoint
            LayerUpdatesToSend = lyrdef.get('LayerProps')
            #print(LayerUpdatesToSend)

            #LOL this returns list index out of range: FeatureLayerCollection.fromitem(item).layers[layer_id] | layer = FeatureLayer.fromitem(NEWview,lyrdef.get('LayerID'))
            #So, loop through layers instead to find the matching layer and def

            #Update Feature Layer level definitions
            for layer in viewFC.layers:
                if lyrdef.get('LayerID') == layer.properties.id:
                    print('      Updating Layer: ' + str(layer.properties.id))
                    print(str(datetime.datetime.now()))
                    #print(LayerUpdatesToSend)
                    layer.manager.update_definition(LayerUpdatesToSend)
                    #NEWview.view_manager.update("'Capabilities': 'Create,Editing,Uploads,Query,Update,Delete'")
            
        print('   View update completed.')

print('All views completed.')



print('Notebook Done')
print(str(datetime.datetime.now()))